"""
schemas.py — Pydantic v2 schemas for all API endpoints.

Naming convention:
  <Model>Base    : shared fields
  <Model>Create  : payload for creation (POST)
  <Model>Update  : payload for partial update (PATCH)
  <Model>Read    : full response schema (GET)
"""
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models import AlertCategory, AlertSeverity, DeviceType
from app.security import sanitize_text


# ─── Shared config ────────────────────────────────────────────────────────────

class _ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ═══════════════════════════════════════════════════════════════════════════════
# Device
# ═══════════════════════════════════════════════════════════════════════════════

class DeviceBase(_ORMModel):
    mac_address:  str
    ip_address:   str
    hostname:     Optional[str]  = None
    vendor:       Optional[str]  = None
    custom_alias: Optional[str]  = None
    device_type:  DeviceType     = DeviceType.unknown
    is_trusted:   bool           = False
    is_online:    bool           = True
    open_ports:   list[int]      = Field(default_factory=list)


class DeviceUpdate(BaseModel):
    """Fields the user is allowed to change."""
    custom_alias: Optional[str]        = Field(None, max_length=100)
    device_type:  Optional[DeviceType] = None
    is_trusted:   Optional[bool]       = None

    @field_validator("custom_alias")
    @classmethod
    def _clean_alias(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        cleaned = sanitize_text(v, max_len=100)
        return cleaned or None


class DeviceRead(DeviceBase):
    id:         int
    first_seen: datetime
    last_seen:  datetime


# ═══════════════════════════════════════════════════════════════════════════════
# ScanHistory
# ═══════════════════════════════════════════════════════════════════════════════

class ScanHistoryRead(_ORMModel):
    id:               int
    timestamp:        datetime
    subnet:           str
    total_hosts_up:   int
    duration_seconds: float
    raw_summary:      dict[str, Any]


class ScanRunResponse(BaseModel):
    status:  str   = "started"
    message: str


# ═══════════════════════════════════════════════════════════════════════════════
# Alert
# ═══════════════════════════════════════════════════════════════════════════════

class AlertRead(_ORMModel):
    id:          int
    timestamp:   datetime
    severity:    AlertSeverity
    category:    AlertCategory
    title:       str
    description: str
    source_ip:   Optional[str] = None
    is_resolved: bool


class AlertResolveResponse(BaseModel):
    id:          int
    is_resolved: bool


# ═══════════════════════════════════════════════════════════════════════════════
# LogReport
# ═══════════════════════════════════════════════════════════════════════════════

class AttackerIpEntry(BaseModel):
    ip:    str
    count: int


class ParsedEvent(BaseModel):
    line:      str
    event_type: str
    ip:        Optional[str] = None
    raw_ts:    Optional[str] = None


class LogReportRead(_ORMModel):
    id:                    int
    filename:              str
    uploaded_at:           datetime
    total_lines:           int
    failed_logins_count:   int
    critical_errors_count: int
    top_attacker_ips:      list[Any]
    parsed_events:         list[Any]


# ═══════════════════════════════════════════════════════════════════════════════
# Dashboard stats
# ═══════════════════════════════════════════════════════════════════════════════

class DeviceTypeCount(BaseModel):
    type:  str
    count: int


class DashboardStats(BaseModel):
    devices_online:          int
    devices_total:           int
    devices_untrusted:       int
    active_alerts:           int
    total_intrusion_attempts: int
    top_attacker_ips:        list[AttackerIpEntry]
    device_type_distribution: list[DeviceTypeCount]
    recent_critical_alerts:  list[AlertRead]
