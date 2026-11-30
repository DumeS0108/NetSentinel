import { useCallback, useEffect, useState } from 'react'
import { api } from '../api/client'
import type { Alert, AlertSeverity } from '../types'

interface AlertFilters {
  severity?: AlertSeverity
  resolved?: boolean
  refreshKey?: number
}

export function useAlerts(filters: AlertFilters = {}) {
  const [alerts, setAlerts] = useState<Alert[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [unresolvedCount, setUnresolvedCount] = useState(0)

  const fetchAlerts = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const params: Record<string, string> = { limit: '200' }
      if (filters.severity) params.severity = filters.severity
      if (filters.resolved !== undefined) params.resolved = String(filters.resolved)
      const data = await api.alerts.list(params)
      setAlerts(data)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Erreur inconnue')
    } finally {
      setLoading(false)
    }
  }, [filters.severity, filters.resolved, filters.refreshKey]) // eslint-disable-line

  const fetchCount = useCallback(async () => {
    try {
      const { unresolved_count } = await api.alerts.count()
      setUnresolvedCount(unresolved_count)
    } catch { /* silent */ }
  }, [])

  useEffect(() => {
    fetchAlerts()
    fetchCount()
  }, [fetchAlerts, fetchCount])

  const resolve = useCallback(async (id: number) => {
    await api.alerts.resolve(id)
    fetchAlerts()
    fetchCount()
  }, [fetchAlerts, fetchCount])

  return { alerts, loading, error, unresolvedCount, refresh: fetchAlerts, refreshCount: fetchCount, resolve }
}
