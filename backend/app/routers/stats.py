"""
routers/stats.py — Endpoint des métriques agrégées pour le dashboard.

GET /api/stats/dashboard : Toutes les métriques du tableau de bord
"""
import logging
from collections import Counter

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Alert, AlertSeverity, Device, DeviceType, LogReport
from app.schemas import (
    AlertRead,
    AttackerIpEntry,
    DashboardStats,
    DeviceTypeCount,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/stats", tags=["Stats"])


@router.get("/dashboard", response_model=DashboardStats)
def get_dashboard_stats(db: Session = Depends(get_db)):
    """
    Retourne toutes les métriques agrégées pour le tableau de bord :
    - Compteurs d'équipements (en ligne, total, non fiables)
    - Alertes actives
    - Total tentatives d'intrusion (logs)
    - Top IPs agressives (agrégées sur tous les rapports)
    - Répartition des types d'appareils
    - 5 dernières alertes critiques non résolues
    """

    # ── Devices ───────────────────────────────────────────────────────────────
    devices_total     = db.query(func.count(Device.id)).scalar() or 0
    devices_online    = db.query(func.count(Device.id)).filter(Device.is_online == True).scalar() or 0   # noqa: E712
    devices_untrusted = db.query(func.count(Device.id)).filter(Device.is_trusted == False).scalar() or 0  # noqa: E712

    # ── Alertes actives ───────────────────────────────────────────────────────
    active_alerts = db.query(func.count(Alert.id)).filter(Alert.is_resolved == False).scalar() or 0  # noqa: E712

    # ── Tentatives d'intrusion (sum des failed logins sur tous les rapports) ──
    total_intrusion_attempts = (
        db.query(func.sum(LogReport.failed_logins_count)).scalar() or 0
    )

    # ── Top IPs agressives (aggrégées tous rapports) ──────────────────────────
    all_reports       = db.query(LogReport).all()
    ip_counter: Counter = Counter()
    for report in all_reports:
        for entry in (report.top_attacker_ips or []):
            if isinstance(entry, dict) and "ip" in entry and "count" in entry:
                ip_counter[entry["ip"]] += entry["count"]

    top_attackers = [
        AttackerIpEntry(ip=ip, count=count)
        for ip, count in ip_counter.most_common(5)
    ]

    # ── Répartition des types d'appareils ────────────────────────────────────
    type_counts = (
        db.query(Device.device_type, func.count(Device.id))
        .group_by(Device.device_type)
        .all()
    )
    device_type_distribution = [
        DeviceTypeCount(type=dt.value if dt else "unknown", count=cnt)
        for dt, cnt in type_counts
    ]

    # ── 5 dernières alertes critiques non résolues ────────────────────────────
    recent_critical = (
        db.query(Alert)
        .filter(
            Alert.is_resolved == False,  # noqa: E712
            Alert.severity    == AlertSeverity.CRITICAL,
        )
        .order_by(Alert.timestamp.desc())
        .limit(5)
        .all()
    )

    return DashboardStats(
        devices_online            = devices_online,
        devices_total             = devices_total,
        devices_untrusted         = devices_untrusted,
        active_alerts             = active_alerts,
        total_intrusion_attempts  = total_intrusion_attempts,
        top_attacker_ips          = top_attackers,
        device_type_distribution  = device_type_distribution,
        recent_critical_alerts    = [AlertRead.model_validate(a) for a in recent_critical],
    )
