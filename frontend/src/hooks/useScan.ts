import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from '../api/client'

export function useScan(onComplete?: () => void) {
  const [scanning, setScanning] = useState(false)
  const [lastScanTime, setLastScanTime] = useState<string | null>(null)
  const [scanMessage, setScanMessage] = useState<string | null>(null)
  const [scanError, setScanError] = useState<string | null>(null)
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null)

  const clearPoll = () => {
    if (intervalRef.current) {
      clearInterval(intervalRef.current)
      intervalRef.current = null
    }
  }

  const triggerScan = useCallback(async () => {
    if (scanning) return
    setScanError(null)
    try {
      const res = await api.scan.run()
      setScanMessage(res.message)
      setScanning(true)

      clearPoll()
      intervalRef.current = setInterval(async () => {
        try {
          const status = await api.scan.status()
          if (!status.scanning) {
            clearPoll()
            setScanning(false)
            setLastScanTime(new Date().toISOString())
            onComplete?.()
          }
        } catch {
          clearPoll()
          setScanning(false)
        }
      }, 2000)
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Erreur lors du lancement du scan'
      setScanError(msg)
      setScanning(false)
      setTimeout(() => setScanError(null), 6000)
    }
  }, [scanning, onComplete])

  useEffect(() => () => clearPoll(), [])

  return { scanning, lastScanTime, scanMessage, scanError, triggerScan }
}
