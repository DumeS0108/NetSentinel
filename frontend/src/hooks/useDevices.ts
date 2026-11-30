import { useCallback, useEffect, useState } from 'react'
import { api } from '../api/client'
import type { Device, DeviceUpdate } from '../types'

interface DeviceFilters {
  online?: boolean
  trusted?: boolean
  search?: string
  refreshKey?: number
}

export function useDevices(filters: DeviceFilters = {}) {
  const [devices, setDevices] = useState<Device[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const fetch = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const params: Record<string, string> = {}
      if (filters.online !== undefined) params.online = String(filters.online)
      if (filters.trusted !== undefined) params.trusted = String(filters.trusted)
      if (filters.search) params.search = filters.search
      const data = await api.devices.list(params)
      setDevices(data)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Erreur inconnue')
    } finally {
      setLoading(false)
    }
  }, [filters.online, filters.trusted, filters.search, filters.refreshKey]) // eslint-disable-line

  useEffect(() => { fetch() }, [fetch])

  const updateDevice = useCallback(async (id: number, data: DeviceUpdate) => {
    await api.devices.update(id, data)
    fetch()
  }, [fetch])

  return { devices, loading, error, refresh: fetch, updateDevice }
}
