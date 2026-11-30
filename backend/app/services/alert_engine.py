"""
services/alert_engine.py — Moteur de création d'alertes.

Utilisé par scanner.py et log_analyzer.py pour centraliser
toute la logique de génération et de persistence des alertes.
"""
import logging
from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from app.models import Alert, AlertCategory, AlertSeverity

logger = logging.getLogger(__name__)


def _create_alert(
    db: Session,
    severity: AlertSeverity,
    category: AlertCategory,
    title: str,
    description: str,
    source_ip: Optional[str] = None,
) -> Alert:
    """Persiste une nouvelle alerte en base et retourne l'objet créé."""
    alert = Alert(
        timestamp=datetime.utcnow(),
        severity=severity,
        category=category,
        title=title,
        description=description,
        source_ip=source_ip,
        is_resolved=False,
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)
    logger.info(f"[ALERT] [{severity}] {title}")
    return alert


# ─── Alertes réseau ───────────────────────────────────────────────────────────

def alert_new_device(db: Session, mac: str, ip: str, vendor: str) -> Alert:
    """Alerte quand un nouvel équipement inconnu apparaît sur le réseau."""
    return _create_alert(
        db,
        severity=AlertSeverity.WARNING,
        category=AlertCategory.NEW_DEVICE,
        title=f"Nouvel équipement détecté : {ip}",
        description=(
            f"Un équipement inconnu a été découvert sur le réseau.\n"
            f"MAC : {mac}\n"
            f"Constructeur : {vendor}\n"
            f"IP : {ip}\n"
            f"Cet appareil n'est pas encore dans l'inventaire de confiance."
        ),
        source_ip=ip,
    )


def alert_device_offline(db: Session, ip: str, mac: str, alias: Optional[str]) -> Alert:
    """Alerte quand un équipement de confiance passe hors ligne."""
    label = alias or ip
    return _create_alert(
        db,
        severity=AlertSeverity.INFO,
        category=AlertCategory.DEVICE_OFFLINE,
        title=f"Équipement de confiance hors ligne : {label}",
        description=(
            f"L'équipement de confiance « {label} » ne répond plus.\n"
            f"MAC : {mac} | Dernière IP connue : {ip}\n"
            f"Vérifiez que l'appareil est bien éteint intentionnellement."
        ),
        source_ip=ip,
    )


def alert_port_change(
    db: Session,
    ip: str,
    mac: str,
    new_ports: list[int],
    sensitive_ports: list[int],
) -> Alert:
    """Alerte CRITICAL quand un port sensible s'ouvre sur un équipement."""
    ports_str = ", ".join(str(p) for p in sensitive_ports)
    return _create_alert(
        db,
        severity=AlertSeverity.CRITICAL,
        category=AlertCategory.PORT_CHANGE,
        title=f"Port(s) sensible(s) ouvert(s) sur {ip}",
        description=(
            f"De nouveaux ports sensibles ont été détectés ouverts sur {ip} (MAC: {mac}).\n"
            f"Ports sensibles détectés : {ports_str}\n"
            f"Tous les ports ouverts : {', '.join(str(p) for p in new_ports)}\n"
            f"Vérifiez qu'aucun service non autorisé n'est en cours d'exécution."
        ),
        source_ip=ip,
    )


# ─── Alertes logs ─────────────────────────────────────────────────────────────

def alert_brute_force(db: Session, ip: str, count: int, filename: str) -> Alert:
    """Alerte CRITICAL quand une IP tente une attaque par force brute."""
    return _create_alert(
        db,
        severity=AlertSeverity.CRITICAL,
        category=AlertCategory.LOG_BRUTEFORCE,
        title=f"Attaque brute-force détectée depuis {ip}",
        description=(
            f"L'adresse IP {ip} a généré {count} tentatives d'authentification "
            f"échouées dans le fichier « {filename} ».\n"
            f"Seuil de détection : > 5 échecs.\n"
            f"Action recommandée : bannir l'IP avec fail2ban ou bloquer au pare-feu."
        ),
        source_ip=ip,
    )


def alert_log_critical_errors(db: Session, count: int, filename: str) -> Alert:
    """Alerte WARNING quand des erreurs critiques système sont trouvées dans les logs."""
    return _create_alert(
        db,
        severity=AlertSeverity.WARNING,
        category=AlertCategory.LOG_ERROR,
        title=f"{count} erreur(s) critique(s) dans {filename}",
        description=(
            f"L'analyse du fichier « {filename} » a révélé {count} ligne(s) "
            f"contenant des erreurs critiques (CRITICAL, ERROR, segfault, kernel panic).\n"
            f"Consultez le rapport d'analyse complet dans l'onglet Analyseur de Logs."
        ),
    )
