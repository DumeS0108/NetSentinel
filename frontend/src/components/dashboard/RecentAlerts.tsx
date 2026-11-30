import { ExternalLink } from 'lucide-react'
import type { Alert } from '../../types'
import { sanitizeDisplayText } from '../../utils/sanitize'
import SeverityBadge from '../ui/SeverityBadge'

function timeAgo(iso: string): string {
  const diff = Date.now() - new Date(iso).getTime()
  const mins = Math.floor(diff / 60000)
  if (mins < 1) return 'à l\'instant'
  if (mins < 60) return `il y a ${mins} min`
  const hours = Math.floor(mins / 60)
  if (hours < 24) return `il y a ${hours}h`
  return `il y a ${Math.floor(hours / 24)}j`
}

const BORDER_COLORS: Record<string, string> = {
  CRITICAL: 'border-l-red-500',
  WARNING:  'border-l-amber-500',
  INFO:     'border-l-blue-500',
}

interface RecentAlertsProps {
  alerts: Alert[]
  onViewAll?: () => void
}

export default function RecentAlerts({ alerts, onViewAll }: RecentAlertsProps) {
  if (!alerts.length) {
    return (
      <div className="flex flex-col items-center justify-center py-10 text-slate-600">
        <span className="text-2xl mb-2">✓</span>
        <span className="text-sm">Aucune alerte critique active</span>
      </div>
    )
  }

  return (
    <div className="space-y-2">
      {alerts.map(alert => (
        <div
          key={alert.id}
          className={`
            flex items-start gap-3 pl-3 pr-4 py-3 rounded-lg bg-slate-800/50
            border-l-2 border border-slate-800/0 ${BORDER_COLORS[alert.severity]}
          `}
        >
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 flex-wrap">
              <SeverityBadge severity={alert.severity} />
              <span className="text-xs text-slate-500">{timeAgo(alert.timestamp)}</span>
            </div>
            <p className="text-sm text-slate-200 font-medium mt-1 truncate">
              {sanitizeDisplayText(alert.title, 255)}
            </p>
            {alert.source_ip && (
              <p className="text-xs text-slate-500 font-mono mt-0.5">{alert.source_ip}</p>
            )}
          </div>
        </div>
      ))}

      {onViewAll && (
        <button
          onClick={onViewAll}
          className="w-full mt-2 py-2 text-xs text-slate-500 hover:text-cyan-400 transition-colors flex items-center justify-center gap-1.5"
        >
          <ExternalLink size={11} />
          Voir toutes les alertes
        </button>
      )}
    </div>
  )
}
