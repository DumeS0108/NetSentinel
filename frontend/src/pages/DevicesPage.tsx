import { RefreshCw, ShieldAlert, ShieldCheck, Wifi } from 'lucide-react'
import DeviceTable from '../components/devices/DeviceTable'
import { useDevices } from '../hooks/useDevices'

interface DevicesPageProps {
  refreshKey: number
  onDeviceUpdated: () => void
}

export default function DevicesPage({ refreshKey, onDeviceUpdated }: DevicesPageProps) {
  const { devices, loading, error, refresh, updateDevice } = useDevices({ refreshKey })

  const onlineCount    = devices.filter(d => d.is_online).length
  const untrustedCount = devices.filter(d => !d.is_trusted).length
  const trustedCount   = devices.filter(d => d.is_trusted).length

  const handleUpdate = async (id: number, data: Parameters<typeof updateDevice>[1]) => {
    await updateDevice(id, data)
    onDeviceUpdated()
  }

  return (
    <div className="space-y-5">
      {/* Summary bar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-3 text-xs">
          <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-800 text-slate-300">
            <Wifi size={13} className="text-emerald-400" />
            <strong className="text-white">{onlineCount}</strong> en ligne
          </span>
          <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-800 text-slate-300">
            <ShieldCheck size={13} className="text-emerald-400" />
            <strong className="text-white">{trustedCount}</strong> approuvés
          </span>
          <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-800 text-slate-300">
            <ShieldAlert size={13} className="text-amber-400" />
            <strong className="text-white">{untrustedCount}</strong> non approuvés
          </span>
        </div>

        <button
          onClick={refresh}
          disabled={loading}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-slate-900 border border-slate-800 text-slate-300 hover:text-white hover:border-slate-700 transition-all"
        >
          <RefreshCw size={13} className={loading ? 'animate-spin' : ''} />
          Actualiser
        </button>
      </div>

      {error && (
        <div className="rounded-xl border border-red-500/30 bg-red-500/10 px-4 py-3 text-xs text-red-400">
          {error}
        </div>
      )}

      <DeviceTable devices={devices} loading={loading} onUpdate={handleUpdate} />
    </div>
  )
}
