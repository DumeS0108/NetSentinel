import { Terminal } from 'lucide-react'
import { useState } from 'react'
import type { ParsedEvent } from '../../types'
import { sanitizeDisplayText } from '../../utils/sanitize'

const EVENT_STYLES: Record<string, { badge: string; row: string; label: string }> = {
  CRITICAL_ERROR: {
    badge: 'bg-red-500/20 text-red-300 border-red-500/40',
    row:   'bg-red-500/10 border-l-2 border-l-red-500 text-red-200',
    label: 'CRITICAL',
  },
  FAILED_LOGIN: {
    badge: 'bg-amber-500/20 text-amber-300 border-amber-500/40',
    row:   'bg-amber-500/5 border-l-2 border-l-amber-500 text-amber-100',
    label: 'AUTH FAIL',
  },
  FIREWALL_BLOCK: {
    badge: 'bg-cyan-500/20 text-cyan-300 border-cyan-500/40',
    row:   'bg-cyan-500/5 border-l-2 border-l-cyan-500 text-cyan-100',
    label: 'FW BLOCK',
  },
  ERROR: {
    badge: 'bg-rose-500/20 text-rose-300 border-rose-500/40',
    row:   'bg-rose-500/5 border-l-2 border-l-rose-500 text-rose-100',
    label: 'ERROR',
  },
}

interface CriticalLinesViewerProps {
  events: ParsedEvent[]
}

export default function CriticalLinesViewer({ events }: CriticalLinesViewerProps) {
  const [typeFilter, setTypeFilter] = useState<string>('ALL')

  const filtered = typeFilter === 'ALL'
    ? events
    : events.filter(e => e.event_type === typeFilter)

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-950 overflow-hidden">
      {/* Console header */}
      <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-2.5 bg-slate-900 border-b border-slate-800">
        <div className="flex items-center gap-2 text-xs text-slate-400 font-medium">
          <Terminal size={14} className="text-cyan-400" />
          <span>Console des événements critiques ({filtered.length})</span>
        </div>

        <div className="flex flex-wrap gap-1">
          {[
            { id: 'ALL',            label: 'Tous' },
            { id: 'FAILED_LOGIN',   label: 'Échecs Auth' },
            { id: 'FIREWALL_BLOCK', label: 'Pare-feu' },
            { id: 'CRITICAL_ERROR', label: 'Critiques' },
          ].map(f => (
            <button
              key={f.id}
              onClick={() => setTypeFilter(f.id)}
              className={`
                px-2.5 py-1 rounded text-xs font-medium transition-colors
                ${typeFilter === f.id
                  ? 'bg-slate-700 text-white'
                  : 'text-slate-500 hover:text-slate-300 hover:bg-slate-800'
                }
              `}
            >
              {f.label}
            </button>
          ))}
        </div>
      </div>

      {/* Console lines */}
      {filtered.length === 0 ? (
        <div className="px-4 py-10 text-center text-xs text-slate-600 font-mono">
          Aucune ligne critique correspondant au filtre.
        </div>
      ) : (
        <div className="max-h-80 overflow-y-auto divide-y divide-slate-900/80 font-mono text-xs">
          {filtered.map((ev, idx) => {
            const style = EVENT_STYLES[ev.event_type] ?? {
              badge: 'bg-slate-700 text-slate-300 border-slate-600',
              row:   'text-slate-300',
              label: ev.event_type,
            }
            return (
              <div
                key={idx}
                className={`flex items-start gap-3 px-3.5 py-2 ${style.row}`}
              >
                <span className="text-slate-600 select-none w-7 text-right flex-shrink-0">
                  {idx + 1}
                </span>
                <span className={`px-1.5 py-0.5 rounded border text-[10px] font-semibold flex-shrink-0 ${style.badge}`}>
                  {style.label}
                </span>
                <span className="break-all leading-relaxed flex-1">{sanitizeDisplayText(ev.line, 500)}</span>
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
