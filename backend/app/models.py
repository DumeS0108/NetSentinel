"""
models.py — SQLAlchemy ORM models for NetSentinel.

Tables:
  - Device        : Équipements réseau découverts
  - ScanHistory   : Historique des scans réseau
  - Alert         : Alertes de sécurité et anomalies
  - LogReport     : Analyses de fichiers logs
"""
import enum
from datetime import datetime

from sqlalchemy import (
    Boolean, Column, DateTime, Enum, Float,
    Integer, JSON, String, Text, Index,
)

from app.database import Base


# ─── Enums ────────────────────────────────────────────────────────────────────

class DeviceType(str, enum.Enum):
    unknown = "unknown"
    router  = "router"
    pc      = "pc"
    mobile  = "mobile"
    iot     = "iot"
    printer = "printer"


class AlertSeverity(str, enum.Enum):
    INFO     = "INFO"
    WARNING  = "WARNING"
    CRITICAL = "CRITICAL"


class AlertCategory(str, enum.Enum):
    NEW_DEVICE     = "NEW_DEVICE"
    DEVICE_OFFLINE = "DEVICE_OFFLINE"
    PORT_CHANGE    = "PORT_CHANGE"
    LOG_BRUTEFORCE = "LOG_BRUTEFORCE"
    LOG_ERROR      = "LOG_ERROR"


# ─── Models ───────────────────────────────────────────────────────────────────

class Device(Base):
    """Équipement réseau découvert lors d'un scan."""
    __tablename__ = "devices"

    id            = Column(Integer, primary_key=True, index=True)
    mac_address   = Column(String(17), unique=True, index=True, nullable=False)
    ip_address    = Column(String(45), nullable=False)                # IPv4/IPv6
    hostname      = Column(String(255), nullable=True)
    vendor        = Column(String(255), nullable=True)                # OUI lookup
    custom_alias  = Column(String(100), nullable=True)                # ex: "Box SFR"
    device_type   = Column(Enum(DeviceType), default=DeviceType.unknown, nullable=False)
    is_trusted    = Column(Boolean, default=False, nullable=False)
    is_online     = Column(Boolean, default=True,  nullable=False)
    open_ports    = Column(JSON, default=list)                        # [22, 80, 443]
    first_seen    = Column(DateTime, default=datetime.utcnow, nullable=False)
    last_seen     = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index("ix_devices_ip", "ip_address"),
    )

    def __repr__(self) -> str:
        label = self.custom_alias or self.hostname or self.ip_address
        return f"<Device {label} [{self.mac_address}]>"


class ScanHistory(Base):
    """Résultat synthétique d'un scan réseau."""
    __tablename__ = "scan_history"

    id                = Column(Integer, primary_key=True, index=True)
    timestamp         = Column(DateTime, default=datetime.utcnow, nullable=False)
    subnet            = Column(String(50), nullable=False)            # ex: "192.168.1.0/24"
    total_hosts_up    = Column(Integer, default=0, nullable=False)
    duration_seconds  = Column(Float,   default=0.0, nullable=False)
    raw_summary       = Column(JSON,    default=dict)                 # snapshot complet

    def __repr__(self) -> str:
        return f"<ScanHistory {self.subnet} @ {self.timestamp} — {self.total_hosts_up} hosts>"


class Alert(Base):
    """Alerte de sécurité ou anomalie réseau."""
    __tablename__ = "alerts"

    id          = Column(Integer, primary_key=True, index=True)
    timestamp   = Column(DateTime, default=datetime.utcnow, nullable=False)
    severity    = Column(Enum(AlertSeverity), nullable=False)
    category    = Column(Enum(AlertCategory), nullable=False)
    title       = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    source_ip   = Column(String(45), nullable=True)
    is_resolved = Column(Boolean, default=False, nullable=False)

    __table_args__ = (
        Index("ix_alerts_severity",    "severity"),
        Index("ix_alerts_is_resolved", "is_resolved"),
        Index("ix_alerts_timestamp",   "timestamp"),
    )

    def __repr__(self) -> str:
        return f"<Alert [{self.severity}] {self.title}>"


class LogReport(Base):
    """Rapport d'analyse d'un fichier log uploadé."""
    __tablename__ = "log_reports"

    id                   = Column(Integer, primary_key=True, index=True)
    filename             = Column(String(255), nullable=False)
    uploaded_at          = Column(DateTime, default=datetime.utcnow, nullable=False)
    total_lines          = Column(Integer, default=0, nullable=False)
    failed_logins_count  = Column(Integer, default=0, nullable=False)
    critical_errors_count = Column(Integer, default=0, nullable=False)
    top_attacker_ips     = Column(JSON, default=list)  # [{ip, count}, ...]
    parsed_events        = Column(JSON, default=list)  # [{line, type, ip, timestamp}, ...]

    def __repr__(self) -> str:
        return f"<LogReport {self.filename} — {self.failed_logins_count} failures>"
