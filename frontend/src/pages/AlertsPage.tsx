import { RefreshCw } from 'lucide-react'
import { useState } from 'react'
import AlertFeed from '../components/alerts/AlertFeed'
import { useAlerts } from '../hooks/useAlerts'

interface AlertsPageProps {
  refreshKey: number
  onAlertResolved: () => void
}

export default function AlertsPage({ refreshKey, onAlertResolved }: AlertsPageProps) {
  const [showResolved, setShowResolved] = useState(false)

  const { alerts, loading, error, refresh, resolve } = useAlerts({
    resolved: showResolved ? true : false,
    refreshKey,
  })

  const handleResolve = async (id: number) => {
    await resolve(id)
    onAlertResolved()
  }

  return (
    <div className="space-y-5">
      {/* Header controls */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-1 p-1 rounded-lg bg-slate-900 border border-slate-800">
          <button
            onClick={() => setShowResolved(false)}
            className={`
              px-3 py-1.5 rounded-md text-xs font-medium transition-all
              ${!showResolved
                ? 'bg-slate-800 text-white shadow'
                : 'text-slate-500 hover:text-slate-300'
              }
            `}
          >
            Alertes actives
          </button>
          <button
            onClick={() => setShowResolved(true)}
            className={`
              px-3 py-1.5 rounded-md text-xs font-medium transition-all
              ${showResolved
                ? 'bg-slate-800 text-white shadow'
                : 'text-slate-500 hover:text-slate-300'
              }
            `}
          >
            Historique résolues
          </button>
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

      <AlertFeed alerts={alerts} loading={loading} onResolve={handleResolve} />
    </div>
  )
}
