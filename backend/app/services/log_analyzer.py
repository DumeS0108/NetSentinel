"""
services/log_analyzer.py — Parseur de logs et détecteur d'attaques durci (anti-ReDoS).

Formats supportés :
  - auth.log Linux (SSH, PAM, sudo)
  - Logs pare-feu UFW / iptables
  - Logs web Apache / Nginx (access + error)
  - Logs génériques (CRITICAL, ERROR, segfault, kernel panic)

Sécurité :
  - Regex bornées (aucun .*? non borné, temps d'exécution linéaire anti-ReDoS)
  - Longueur de ligne bornée (MAX_LINE_LENGTH = 2048) et max 50 000 lignes
  - Validation IPv4 stricte via ipaddress
  - Assainissement des lignes extraites avant persistance en base
"""
import ipaddress
import logging
import os
import re
from collections import Counter
from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from app.models import LogReport
from app.security import sanitize_text
from app.services import alert_engine

logger = logging.getLogger(__name__)

BRUTEFORCE_THRESHOLD: int = int(os.getenv("BRUTEFORCE_THRESHOLD", "5"))
MAX_LINE_LENGTH: int      = 2048
MAX_LINES: int            = 50_000


# ═══════════════════════════════════════════════════════════════════════════════
# Patterns Regex compilés & bornés (anti-ReDoS)
# ═══════════════════════════════════════════════════════════════════════════════

_IPV4 = (
    r"(?<!\d)"
    r"((?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)"
    r"(?:\.(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)){3})"
    r"(?!\d)"
)

# ── Authentifications échouées ─────────────────────────────────────────────────
_RE_FAILED_PASSWORD = re.compile(
    rf"Failed password for (?:invalid user )?\S{{1,64}} from {_IPV4} port \d{{1,5}} ssh\d*",
    re.IGNORECASE,
)
_RE_INVALID_USER = re.compile(
    rf"Invalid user \S{{1,64}} from {_IPV4}\b",
    re.IGNORECASE,
)
_RE_AUTH_FAILURE = re.compile(
    rf"authentication failure\b[^;\n]{{0,180}}\brhost={_IPV4}",
    re.IGNORECASE,
)

# ── Pare-feu ───────────────────────────────────────────────────────────────────
_RE_UFW_BLOCK = re.compile(
    rf"\[UFW BLOCK\][^\n]{{0,240}}\bSRC={_IPV4}",
    re.IGNORECASE,
)
_RE_IPTABLES_DROP = re.compile(
    rf"\b(?:DENY|DROP|REJECT)\b[^\n]{{0,240}}\bSRC={_IPV4}",
    re.IGNORECASE,
)

# ── Erreurs système critiques ──────────────────────────────────────────────────
_RE_CRITICAL = re.compile(
    r"\b(?:CRITICAL|PANIC|kernel panic|segfault|oom-killer|Out of memory)\b",
    re.IGNORECASE,
)
_RE_ERROR = re.compile(
    r"\b(?:ERROR|FATAL|EMERG|ALERT)\b",
    re.IGNORECASE,
)

# ── Timestamp courant dans les logs ───────────────────────────────────────────
_RE_TIMESTAMP = re.compile(
    r"^([A-Za-z]{3}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2})",
)


# ═══════════════════════════════════════════════════════════════════════════════
# Parseur principal
# ═══════════════════════════════════════════════════════════════════════════════

def _valid_ipv4(candidate: str) -> Optional[str]:
    try:
        return str(ipaddress.IPv4Address(candidate))
    except ValueError:
        return None


def _extract_timestamp(line: str) -> Optional[str]:
    m = _RE_TIMESTAMP.match(line)
    return m.group(1) if m else None


def _parse_line(line: str) -> Optional[dict]:
    """
    Analyse une ligne de log bornée (anti-ReDoS).
    Retourne un dict {event_type, ip, raw_ts, line} ou None si non pertinent.
    """
    bounded = line[:MAX_LINE_LENGTH]
    ts = _extract_timestamp(bounded)
    clean_line = sanitize_text(bounded, max_len=500) or ""

    # 1. Failed password
    m = _RE_FAILED_PASSWORD.search(bounded)
    if m:
        ip = _valid_ipv4(m.group(1))
        if ip:
            return {"event_type": "FAILED_LOGIN", "ip": ip, "raw_ts": ts, "line": clean_line}

    # 2. Invalid user
    m = _RE_INVALID_USER.search(bounded)
    if m:
        ip = _valid_ipv4(m.group(1))
        if ip:
            return {"event_type": "FAILED_LOGIN", "ip": ip, "raw_ts": ts, "line": clean_line}

    # 3. Auth failure (rhost)
    m = _RE_AUTH_FAILURE.search(bounded)
    if m:
        ip = _valid_ipv4(m.group(1))
        if ip:
            return {"event_type": "FAILED_LOGIN", "ip": ip, "raw_ts": ts, "line": clean_line}

    # 4. UFW BLOCK
    m = _RE_UFW_BLOCK.search(bounded)
    if m:
        ip = _valid_ipv4(m.group(1))
        if ip:
            return {"event_type": "FIREWALL_BLOCK", "ip": ip, "raw_ts": ts, "line": clean_line}

    # 5. iptables DENY/DROP
    m = _RE_IPTABLES_DROP.search(bounded)
    if m:
        ip = _valid_ipv4(m.group(1))
        if ip:
            return {"event_type": "FIREWALL_BLOCK", "ip": ip, "raw_ts": ts, "line": clean_line}

    # 6. Erreurs critiques système
    if _RE_CRITICAL.search(bounded):
        return {"event_type": "CRITICAL_ERROR", "ip": None, "raw_ts": ts, "line": clean_line}

    # 7. Erreurs générales
    if _RE_ERROR.search(bounded):
        return {"event_type": "ERROR", "ip": None, "raw_ts": ts, "line": clean_line}

    return None


# ═══════════════════════════════════════════════════════════════════════════════
# Point d'entrée principal
# ═══════════════════════════════════════════════════════════════════════════════

def analyze_log_file(
    db: Session,
    content: str,
    filename: str,
) -> LogReport:
    """
    Parse un fichier log, détecte les anomalies, génère les alertes
    et sauvegarde le rapport en base.
    """
    all_lines     = content.splitlines()
    lines         = all_lines[:MAX_LINES]
    total_lines   = len(lines)
    parsed_events: list[dict] = []
    ip_fail_counts: Counter   = Counter()
    critical_errors_count     = 0
    failed_logins_count       = 0

    safe_filename = sanitize_text(filename, max_len=120) or "upload.log"
    if len(all_lines) > MAX_LINES:
        logger.warning(f"[LogAnalyzer] Fichier tronqué à {MAX_LINES} lignes (reçu {len(all_lines)})")

    logger.info(f"[LogAnalyzer] Analyse de « {safe_filename} » ({total_lines} lignes)")

    for line in lines:
        if not line.strip():
            continue

        event = _parse_line(line)
        if event is None:
            continue

        parsed_events.append(event)

        if event["event_type"] == "FAILED_LOGIN":
            failed_logins_count += 1
            if event["ip"]:
                ip_fail_counts[event["ip"]] += 1

        elif event["event_type"] in ("CRITICAL_ERROR", "ERROR"):
            critical_errors_count += 1

    # ── Détection brute-force (> seuil) ────────────────────────────────────────
    for ip, count in ip_fail_counts.items():
        if count > BRUTEFORCE_THRESHOLD:
            logger.warning(f"[LogAnalyzer] Brute-force détecté : {ip} ({count} échecs)")
            alert_engine.alert_brute_force(db, ip=ip, count=count, filename=safe_filename)

    # ── Alerte si erreurs critiques ───────────────────────────────────────────
    if critical_errors_count > 0:
        alert_engine.alert_log_critical_errors(
            db, count=critical_errors_count, filename=safe_filename
        )

    # ── Top attaquants ────────────────────────────────────────────────────────
    top_attackers = [
        {"ip": ip, "count": count}
        for ip, count in ip_fail_counts.most_common(10)
    ]

    # ── Limitation des événements parsés (max 200 pour le JSON) ──────────────
    critical_events = [
        e for e in parsed_events
        if e["event_type"] in ("FAILED_LOGIN", "CRITICAL_ERROR", "ERROR", "FIREWALL_BLOCK")
    ][:200]

    # ── Persistance du rapport ────────────────────────────────────────────────
    report = LogReport(
        filename              = safe_filename,
        uploaded_at           = datetime.utcnow(),
        total_lines           = total_lines,
        failed_logins_count   = failed_logins_count,
        critical_errors_count = critical_errors_count,
        top_attacker_ips      = top_attackers,
        parsed_events         = critical_events,
    )
    db.add(report)
    db.commit()
    db.refresh(report)

    logger.info(
        f"[LogAnalyzer] Rapport créé (id={report.id}) — "
        f"{failed_logins_count} échecs, {critical_errors_count} erreurs critiques, "
        f"{len(ip_fail_counts)} IPs suspectes"
    )

    return report
