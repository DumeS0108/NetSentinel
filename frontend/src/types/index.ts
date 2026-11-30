// ─── Enums ────────────────────────────────────────────────────────────────────

export type DeviceType = 'unknown' | 'router' | 'pc' | 'mobile' | 'iot' | 'printer'
export type AlertSeverity = 'INFO' | 'WARNING' | 'CRITICAL'
export type AlertCategory =
  | 'NEW_DEVICE'
  | 'DEVICE_OFFLINE'
  | 'PORT_CHANGE'
  | 'LOG_BRUTEFORCE'
  | 'LOG_ERROR'

// ─── Models ───────────────────────────────────────────────────────────────────

export interface Device {
  id: number
  mac_address: string
  ip_address: string
  hostname: string | null
  vendor: string | null
  custom_alias: string | null
  device_type: DeviceType
  is_trusted: boolean
  is_online: boolean
  open_ports: number[]
  first_seen: string
  last_seen: string
}

export interface DeviceUpdate {
  custom_alias?: string | null
  device_type?: DeviceType
  is_trusted?: boolean
}

export interface ScanStatus {
  scanning: boolean
}

export interface ScanRunResponse {
  status: string
  message: string
}

export interface Alert {
  id: number
  timestamp: string
  severity: AlertSeverity
  category: AlertCategory
  title: string
  description: string
  source_ip: string | null
  is_resolved: boolean
}

export interface AttackerIp {
  ip: string
  count: number
}

export interface ParsedEvent {
  line: string
  event_type: string
  ip: string | null
  raw_ts: string | null
}

export interface LogReport {
  id: number
  filename: string
  uploaded_at: string
  total_lines: number
  failed_logins_count: number
  critical_errors_count: number
  top_attacker_ips: AttackerIp[]
  parsed_events: ParsedEvent[]
}

export interface DeviceTypeCount {
  type: DeviceType
  count: number
}

export interface DashboardStats {
  devices_online: number
  devices_total: number
  devices_untrusted: number
  active_alerts: number
  total_intrusion_attempts: number
  top_attacker_ips: AttackerIp[]
  device_type_distribution: DeviceTypeCount[]
  recent_critical_alerts: Alert[]
}

export interface AlertCountResponse {
  unresolved_count: number
}

// ─── UI helpers ───────────────────────────────────────────────────────────────

export type TabId = 'dashboard' | 'devices' | 'alerts' | 'logs'
