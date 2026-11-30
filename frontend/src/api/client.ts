import type {
  Alert,
  AlertCountResponse,
  DashboardStats,
  Device,
  DeviceUpdate,
  LogReport,
  ScanRunResponse,
  ScanStatus,
} from '../types'

const BASE = '/api'
const API_KEY = (import.meta.env.VITE_API_KEY ?? '').trim()

function buildHeaders(extra?: HeadersInit): Headers {
  const headers = new Headers(extra)
  if (API_KEY) {
    headers.set('X-API-Key', API_KEY)
  }
  return headers
}

// ─── Generic fetch helper ─────────────────────────────────────────────────────

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    ...init,
    headers: buildHeaders(init?.headers),
  })
  if (!res.ok) {
    let detail = `HTTP ${res.status}`
    try {
      const json = await res.json()
      detail = json.detail || json.error || detail
    } catch { /* ignore */ }
    throw new Error(detail)
  }
  return res.json() as Promise<T>
}

// ─── API client ───────────────────────────────────────────────────────────────

export const api = {
  health: () => req<{ status: string }>('/health'),

  devices: {
    list: (params?: Record<string, string>) => {
      const qs = params ? '?' + new URLSearchParams(params).toString() : ''
      return req<Device[]>(`/devices${qs}`)
    },
    get: (id: number) => req<Device>(`/devices/${id}`),
    update: (id: number, data: DeviceUpdate) =>
      req<Device>(`/devices/${id}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data),
      }),
  },

  scan: {
    run: () => req<ScanRunResponse>('/scan/run', { method: 'POST' }),
    status: () => req<ScanStatus>('/scan/status'),
    history: () => req<unknown[]>('/scan/history'),
  },

  alerts: {
    list: (params?: Record<string, string>) => {
      const qs = params ? '?' + new URLSearchParams(params).toString() : ''
      return req<Alert[]>(`/alerts${qs}`)
    },
    resolve: (id: number) =>
      req<{ id: number; is_resolved: boolean }>(`/alerts/${id}/resolve`, {
        method: 'PATCH',
      }),
    count: () => req<AlertCountResponse>('/alerts/count'),
  },

  logs: {
    upload: async (file: File): Promise<LogReport> => {
      const form = new FormData()
      form.append('file', file)
      const res = await fetch(`${BASE}/logs/upload`, {
        method: 'POST',
        headers: buildHeaders(),
        body: form,
      })
      if (!res.ok) {
        let detail = `HTTP ${res.status}`
        try { const j = await res.json(); detail = j.detail || detail } catch { /* */ }
        throw new Error(detail)
      }
      return res.json()
    },
    reports: (limit = 20) => req<LogReport[]>(`/logs/reports?limit=${limit}`),
    sample: async (): Promise<string> => {
      const res = await fetch(`${BASE}/logs/sample`, { headers: buildHeaders() })
      if (!res.ok) throw new Error(`HTTP ${res.status}`)
      return res.text()
    },
  },

  stats: {
    dashboard: () => req<DashboardStats>('/stats/dashboard'),
  },
}
