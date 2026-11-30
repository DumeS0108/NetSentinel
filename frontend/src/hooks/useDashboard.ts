import { useCallback, useEffect, useState } from 'react'
import { api } from '../api/client'
import type { DashboardStats } from '../types'

export function useDashboard(refreshKey = 0) {
  const [stats, setStats] = useState<DashboardStats | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const fetch = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const data = await api.stats.dashboard()
      setStats(data)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Erreur inconnue')
    } finally {
      setLoading(false)
    }
  }, [refreshKey]) // eslint-disable-line

  useEffect(() => { fetch() }, [fetch])

  return { stats, loading, error, refresh: fetch }
}
