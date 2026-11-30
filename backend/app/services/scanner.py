"""
services/scanner.py — Moteur de découverte réseau NetSentinel.

Fonctionnalités :
  - Détection automatique de l'interface active et du sous-réseau
  - ARP sweep via Scapy (admin/Npcap) avec fallback ping sweep
  - Résolution MAC, hostname (rDNS / NetBIOS) et constructeur (OUI)
  - Scan des top 20 ports critiques via sockets concurrents
  - Moteur de diff : détecte nouveaux équipements, offline, et changements de ports
  - Génération automatique d'alertes via alert_engine
"""
import logging
import os
import socket
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from app.models import Device, ScanHistory
from app.security import sanitize_text
from app.services import alert_engine
from app.utils.network import (
    detect_network,
    expand_subnet,
    ping_host,
    validate_private_ip,
    validate_private_subnet,
)
from app.utils.oui_lookup import format_mac, lookup_vendor

logger = logging.getLogger(__name__)

# ─── Configuration ────────────────────────────────────────────────────────────

CRITICAL_PORTS: list[int] = [
    21, 22, 23, 25, 53, 80, 110, 139,
    443, 445, 1900, 3306, 3389, 5432,
    8000, 8080, 8443,
]

SENSITIVE_PORTS: set[int] = {21, 22, 23, 445, 3389}

PORT_SCAN_TIMEOUT: float = float(os.getenv("PORT_SCAN_TIMEOUT", "0.5"))
SCAN_TIMEOUT: float      = float(os.getenv("SCAN_TIMEOUT", "2"))


# ═══════════════════════════════════════════════════════════════════════════════
# Découverte réseau
# ═══════════════════════════════════════════════════════════════════════════════

def _arp_scan(subnet: str) -> list[dict]:
    """
    ARP sweep via Scapy — nécessite des droits admin/root ou Npcap sur Windows.
    Retourne une liste de dicts {ip, mac}.
    """
    network = validate_private_subnet(subnet)
    from scapy.all import ARP, Ether, srp  # type: ignore
    logger.info(f"[Scanner] ARP sweep sur {network}")

    pkt = Ether(dst="ff:ff:ff:ff:ff:ff") / ARP(pdst=str(network))
    answered, _ = srp(pkt, timeout=SCAN_TIMEOUT, verbose=False)

    results = []
    for _, rcv in answered:
        try:
            valid_ip = str(validate_private_ip(rcv.psrc))
        except ValueError:
            continue
        results.append({
            "ip":  valid_ip,
            "mac": format_mac(rcv.hwsrc),
        })
    return results


def _ping_sweep(subnet: str) -> list[dict]:
    """
    Fallback : ping sweep pur Python (ne récupère pas les adresses MAC).
    Retourne une liste de dicts {ip, mac=None}.
    """
    network = validate_private_subnet(subnet)
    logger.info(f"[Scanner] Ping sweep (fallback) sur {network}")
    hosts = expand_subnet(str(network))

    alive = []
    with ThreadPoolExecutor(max_workers=50) as executor:
        future_to_ip = {executor.submit(ping_host, ip, SCAN_TIMEOUT): ip for ip in hosts}
        for future in as_completed(future_to_ip):
            ip = future_to_ip[future]
            try:
                if future.result():
                    alive.append({"ip": ip, "mac": None})
            except Exception:
                pass
    return alive


def _resolve_hostname(ip: str) -> Optional[str]:
    """Résolution DNS inverse avec validation IP privée et assainissement."""
    try:
        addr = validate_private_ip(ip)
        hostname, _, _ = socket.gethostbyaddr(str(addr))
        return sanitize_text(hostname, max_len=255) or None
    except (ValueError, socket.herror, socket.gaierror, OSError):
        return None


def _scan_ports(ip: str) -> list[int]:
    """Scanne les CRITICAL_PORTS via sockets TCP sur IP privée validée."""
    try:
        addr = str(validate_private_ip(ip))
    except ValueError:
        return []

    open_ports = []

    def _check(port: int) -> Optional[int]:
        try:
            with socket.create_connection((addr, port), timeout=PORT_SCAN_TIMEOUT):
                return port
        except (socket.timeout, ConnectionRefusedError, OSError):
            return None

    with ThreadPoolExecutor(max_workers=len(CRITICAL_PORTS)) as executor:
        futures = {executor.submit(_check, p): p for p in CRITICAL_PORTS}
        for future in as_completed(futures):
            result = future.result()
            if result is not None:
                open_ports.append(result)

    return sorted(open_ports)


def _discover_hosts(subnet: str) -> list[dict]:
    """
    Essaie ARP scan d'abord (Scapy), retombe sur ping sweep si échec.
    Retourne: [{ip, mac}]
    """
    try:
        results = _arp_scan(subnet)
        if results:
            return results
    except Exception as e:
        logger.warning(f"[Scanner] ARP scan indisponible ({e}), bascule sur ping sweep.")

    return _ping_sweep(subnet)


# ═══════════════════════════════════════════════════════════════════════════════
# Moteur de diff & alertes
# ═══════════════════════════════════════════════════════════════════════════════

def _apply_diff(
    db: Session,
    discovered: list[dict],
    scan_results: list[dict],
) -> None:
    """
    Compare les résultats du scan avec l'état en base et génère les alertes :
      - NEW_DEVICE     : MAC inconnue
      - DEVICE_OFFLINE : équipement de confiance hors ligne
      - PORT_CHANGE    : port sensible nouvellement ouvert
    """
    discovered_macs = {h["mac"] for h in discovered if h.get("mac")}
    discovered_ips  = {h["ip"]  for h in discovered}

    all_known = db.query(Device).all()
    known_by_mac = {d.mac_address: d for d in all_known if d.mac_address}
    known_by_ip  = {d.ip_address:  d for d in all_known}

    # ── Nouveaux équipements (MAC inconnue) ───────────────────────────────────
    for host in scan_results:
        mac = host.get("mac")
        ip  = host["ip"]

        if mac and mac not in known_by_mac:
            logger.info(f"[Diff] Nouveau device : {ip} ({mac})")
            alert_engine.alert_new_device(db, mac=mac, ip=ip, vendor=host.get("vendor", "?"))

        elif not mac and ip not in known_by_ip:
            # Ping-only (pas de MAC) : signalement quand même
            logger.info(f"[Diff] Nouveau device (sans MAC) : {ip}")
            alert_engine.alert_new_device(db, mac="N/A", ip=ip, vendor="Unknown")

    # ── Équipements de confiance passés hors ligne ────────────────────────────
    for device in all_known:
        if not device.is_trusted:
            continue
        was_online = device.is_online
        still_online = (
            device.mac_address in discovered_macs
            or device.ip_address in discovered_ips
        )
        if was_online and not still_online:
            logger.info(f"[Diff] Device de confiance hors ligne : {device.ip_address}")
            alert_engine.alert_device_offline(
                db, ip=device.ip_address,
                mac=device.mac_address,
                alias=device.custom_alias,
            )

    # ── Changements de ports sensibles ───────────────────────────────────────
    for host in scan_results:
        mac = host.get("mac")
        ip  = host["ip"]
        new_ports = set(host.get("open_ports", []))

        device = known_by_mac.get(mac) if mac else known_by_ip.get(ip)
        if device is None:
            continue

        old_ports      = set(device.open_ports or [])
        newly_opened   = new_ports - old_ports
        new_sensitive  = list(newly_opened & SENSITIVE_PORTS)

        if new_sensitive:
            logger.warning(f"[Diff] Ports sensibles ouverts sur {ip}: {new_sensitive}")
            alert_engine.alert_port_change(
                db, ip=ip, mac=mac or "N/A",
                new_ports=list(new_ports),
                sensitive_ports=new_sensitive,
            )


# ═══════════════════════════════════════════════════════════════════════════════
# Scan principal
# ═══════════════════════════════════════════════════════════════════════════════

def _synthetic_mac(ip: str) -> str:
    """Génère une adresse MAC déterministe localement administrée depuis l'IPv4."""
    parts = ip.split(".")
    if len(parts) == 4 and all(p.isdigit() for p in parts):
        return f"02:00:{int(parts[0]):02X}:{int(parts[1]):02X}:{int(parts[2]):02X}:{int(parts[3]):02X}"
    return "02:00:00:00:00:01"


def _upsert_device(db: Session, host: dict) -> None:
    """Crée ou met à jour un Device en base depuis les données du scan."""
    mac = host.get("mac")
    ip  = host["ip"]
    now = datetime.utcnow()

    if mac:
        device = db.query(Device).filter(Device.mac_address == mac).first()
    else:
        device = db.query(Device).filter(Device.ip_address == ip).first()

    if device:
        device.ip_address = ip
        device.hostname   = host.get("hostname") or device.hostname
        device.vendor     = host.get("vendor")   or device.vendor
        device.is_online  = True
        device.open_ports = host.get("open_ports", device.open_ports or [])
        device.last_seen  = now
    else:
        device = Device(
            mac_address  = mac or _synthetic_mac(ip),
            ip_address   = ip,
            hostname     = host.get("hostname"),
            vendor       = host.get("vendor"),
            is_online    = True,
            open_ports   = host.get("open_ports", []),
            first_seen   = now,
            last_seen    = now,
        )
        db.add(device)

    db.commit()


def run_network_scan(db: Session) -> dict:
    """
    Lance un scan réseau complet et retourne un résumé.
    Appelé par le router en BackgroundTask.
    """
    start_time = datetime.utcnow()
    logger.info("[Scanner] Début du scan réseau...")

    # 1. Détection et validation stricte du réseau privé local
    net = detect_network()
    local_ip = net["local_ip"]
    subnet   = net["subnet"]

    if not subnet:
        logger.error("[Scanner] Impossible de détecter un sous-réseau privé local.")
        return {"error": "Réseau privé local non détecté"}

    try:
        subnet = str(validate_private_subnet(subnet))
    except ValueError as e:
        logger.error(f"[Scanner] Sous-réseau rejeté : {e}")
        return {"error": str(e)}

    logger.info(f"[Scanner] Sous-réseau cible : {subnet}")

    # 2. Découverte des hôtes (ARP ou Ping)
    discovered = _discover_hosts(subnet)
    logger.info(f"[Scanner] {len(discovered)} hôte(s) actif(s) trouvé(s)")

    # 3. Enrichissement : hostname, vendor, ports
    scan_results = []
    for host in discovered:
        ip  = host["ip"]
        mac = host.get("mac")

        hostname = _resolve_hostname(ip)
        vendor   = sanitize_text(lookup_vendor(mac) if mac else "Unknown", max_len=255) or "Unknown"
        ports    = _scan_ports(ip)

        enriched = {
            "ip":         ip,
            "mac":        mac,
            "hostname":   hostname,
            "vendor":     vendor,
            "open_ports": ports,
        }
        scan_results.append(enriched)
        logger.debug(f"  → {ip} | {mac} | {hostname} | ports={ports}")

    # 4. Moteur de diff & alertes (AVANT mise à jour is_online / upsert pour comparer avec l'ancien état)
    _apply_diff(db, discovered, scan_results)

    # 5. Marquer les devices absents comme hors ligne
    all_devices = db.query(Device).filter(Device.is_online == True).all()
    alive_ips   = {h["ip"] for h in discovered}
    alive_macs  = {h["mac"] for h in discovered if h.get("mac")}

    for device in all_devices:
        still_alive = (
            device.ip_address  in alive_ips or
            device.mac_address in alive_macs
        )
        if not still_alive:
            device.is_online = False
            device.last_seen = datetime.utcnow()
    db.commit()

    # 6. Upsert des devices en base
    for host in scan_results:
        _upsert_device(db, host)

    # 7. Enregistrement de l'historique
    duration = (datetime.utcnow() - start_time).total_seconds()
    history  = ScanHistory(
        timestamp        = start_time,
        subnet           = subnet,
        total_hosts_up   = len(scan_results),
        duration_seconds = round(duration, 2),
        raw_summary      = {
            "local_ip": local_ip,
            "hosts":    scan_results,
        },
    )
    db.add(history)
    db.commit()

    logger.info(f"[Scanner] Scan terminé en {duration:.2f}s — {len(scan_results)} hôtes")

    return {
        "subnet":           subnet,
        "total_hosts_up":   len(scan_results),
        "duration_seconds": round(duration, 2),
    }
