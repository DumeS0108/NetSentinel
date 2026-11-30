import {
  AlertCircle,
  AlertTriangle,
  Bell,
  CheckCircle2,
  Info,
  Loader2,
  type LucideIcon,
} from 'lucide-react'
import { useState } from 'react'
import type { Alert, AlertSeverity } from '../../types'
import { sanitizeDisplayText } from '../../utils/sanitize'
import SeverityBadge from '../ui/SeverityBadge'

type SeverityFilter = AlertSeverity | 'ALL'

const FILTERS: { id: SeverityFilter; label: string }[] = [
  { id: 'ALL',      label: 'Toutes' },
  { id: 'CRITICAL', label: 'Critique' },
  { id: 'WARNING',  label: 'Avertissement' },
  { id: 'INFO',     label: 'Info' },
]

const BORDER_LEFT: Record<AlertSeverity, string> = {
  CRITICAL: 'border-l-red-500',
  WARNING:  'border-l-amber-500',
  INFO:     'border-l-blue-500',
}

const CATEGORY_ICONS: Record<string, { icon: LucideIcon; label: string }> = {
  NEW_DEVICE:     { icon: Info,          label: 'Nouvel équipement' },
  DEVICE_OFFLINE: { icon: AlertTriangle, label: 'Hors ligne' },
  PORT_CHANGE:    { icon: AlertCircle,   label: 'Changement de port' },
  LOG_BRUTEFORCE: { icon: AlertCircle,   label: 'Brute-force' },
  LOG_ERROR:      { icon: AlertTriangle, label: 'Erreur système' },
}

function formatTs(iso: string): string {
  return new Date(iso).toLocaleString('fr-FR', {
    day: '2-digit', month: '2-digit', year: 'numeric',
    hour: '2-digit', minute: '2-digit',
  })
}

interface AlertFeedProps {
  alerts: Alert[]
  loading: boolean
  onResolve: (id: number) => Promise<void>
}

export default function AlertFeed({ alerts, loading, onResolve }: AlertFeedProps) {
  const [filter, setFilter]      = useState<SeverityFilter>('ALL')
  const [resolving, setResolving] = useState<number | null>(null)

  const filtered = filter === 'ALL' ? alerts : alerts.filter(a => a.severity === filter)

  const handleResolve = async (id: number) => {
    setResolving(id)
    try { await onResolve(id) }
    finally { setResolving(null) }
  }

  return (
    <div className="space-y-4">
      {/* Filtres */}
      <div className="flex flex-wrap gap-2">
        {FILTERS.map(f => (
          <button
            key={f.id}
            onClick={() => setFilter(f.id)}
            className={`
              px-4 py-2 rounded-lg text-sm font-medium transition-all
              ${filter === f.id
                ? 'bg-slate-700 text-white'
                : 'text-slate-500 hover:text-slate-300 hover:bg-slate-800/60'
              }
            `}
          >
            {f.label}
            <span className="ml-2 text-xs opacity-60">
              {f.id === 'ALL'
                ? alerts.length
                : alerts.filter(a => a.severity === f.id).length
              }
            </span>
          </button>
        ))}
      </div>

      {/* Feed */}
      {loading ? (
        <div className="flex items-center justify-center py-16 text-slate-600 text-sm gap-2">
          <Loader2 size={16} className="animate-spin" />
          Chargement…
        </div>
      ) : filtered.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-20 text-slate-600">
          <Bell size={36} className="mb-3 opacity-20" />
          <p className="text-sm">Aucune alerte dans cette catégorie</p>
        </div>
      ) : (
        <div className="space-y-2">
          {filtered.map(alert => {
            const catInfo = CATEGORY_ICONS[alert.category]
            const CatIcon = catInfo?.icon ?? Info
            return (
              <div
                key={alert.id}
                className={`
                  flex gap-4 pl-4 pr-5 py-4 rounded-xl bg-slate-900 border border-slate-800
                  border-l-2 ${BORDER_LEFT[alert.severity]}
                  ${alert.is_resolved ? 'opacity-50' : ''}
                  transition-opacity
                `}
              >
                {/* Icône */}
                <div className="flex-shrink-0 mt-0.5">
                  <CatIcon
                    size={18}
                    className={
                      alert.severity === 'CRITICAL' ? 'text-red-400' :
                      alert.severity === 'WARNING'  ? 'text-amber-400' :
                      'text-blue-400'
                    }
                  />
                </div>

                {/* Contenu */}
                <div className="flex-1 min-w-0">
                  <div className="flex flex-wrap items-center gap-2 mb-1">
                    <SeverityBadge severity={alert.severity} />
                    {catInfo && (
                      <span className="text-xs text-slate-600">{catInfo.label}</span>
                    )}
                    <span className="text-xs text-slate-600 ml-auto">
                      {formatTs(alert.timestamp)}
                    </span>
                  </div>

                  <p className={`text-sm font-semibold ${alert.is_resolved ? 'line-through text-slate-500' : 'text-slate-100'}`}>
                    {sanitizeDisplayText(alert.title, 255)}
                  </p>

                  <p className="text-xs text-slate-500 mt-1 leading-relaxed whitespace-pre-line">
                    {sanitizeDisplayText(alert.description.split('\n').slice(0, 2).join('\n'), 500)}
                  </p>

                  {alert.source_ip && (
                    <span className="inline-block mt-1.5 text-xs font-mono text-slate-500 bg-slate-800 px-2 py-0.5 rounded">
                      {alert.source_ip}
                    </span>
                  )}
                </div>

                {/* Actions */}
                {!alert.is_resolved && (
                  <div className="flex-shrink-0 self-start">
                    <button
                      onClick={() => handleResolve(alert.id)}
                      disabled={resolving === alert.id}
                      className="
                        flex items-center gap-1.5 px-3 py-1.5 rounded-lg
                        text-xs font-medium text-emerald-400
                        bg-emerald-500/10 border border-emerald-500/20
                        hover:bg-emerald-500/20 transition-all
                        disabled:opacity-50 disabled:cursor-not-allowed
                      "
                    >
                      {resolving === alert.id
                        ? <Loader2 size={12} className="animate-spin" />
                        : <CheckCircle2 size={12} />
                      }
                      Marquer comme résolu
                    </button>
                  </div>
                )}

                {alert.is_resolved && (
                  <div className="flex-shrink-0 self-start">
                    <span className="flex items-center gap-1 text-xs text-slate-600">
                      <CheckCircle2 size={12} />
                      Résolu
                    </span>
                  </div>
                )}
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}


