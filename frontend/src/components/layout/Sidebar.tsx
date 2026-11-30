import {
  Activity,
  Bell,
  FileText,
  LayoutDashboard,
  Loader2,
  type LucideIcon,
  Network,
  Radar,
  Shield,
} from 'lucide-react'
import type { TabId } from '../../types'

interface NavItem {
  id: TabId
  label: string
  icon: LucideIcon
}

const NAV_ITEMS: NavItem[] = [
  { id: 'dashboard', label: 'Vue d\'ensemble',   icon: LayoutDashboard },
  { id: 'devices',   label: 'Inventaire Réseau', icon: Network },
  { id: 'alerts',    label: 'Centre d\'Alertes', icon: Bell },
  { id: 'logs',      label: 'Analyseur de Logs', icon: FileText },
]

interface SidebarProps {
  activeTab: TabId
  onTabChange: (tab: TabId) => void
  alertCount: number
  scanning: boolean
  onScan: () => void
}

export default function Sidebar({
  activeTab,
  onTabChange,
  alertCount,
  scanning,
  onScan,
}: SidebarProps) {
  return (
    <aside className="w-60 flex-shrink-0 flex flex-col bg-slate-900 border-r border-slate-800">
      {/* Logo */}
      <div className="px-5 py-5 border-b border-slate-800">
        <div className="flex items-center gap-2.5">
          <div className="relative">
            <Shield size={28} className="text-cyan-400" />
            <span className="absolute -top-0.5 -right-0.5 w-2.5 h-2.5 rounded-full bg-emerald-500 ring-2 ring-slate-900" />
          </div>
          <div>
            <h1 className="font-bold text-lg tracking-tight text-white leading-none">
              NetSentinel
            </h1>
            <p className="text-xs text-slate-500 mt-0.5">SOC Dashboard</p>
          </div>
        </div>
      </div>

      {/* Scan button */}
      <div className="px-4 py-4 border-b border-slate-800">
        <button
          onClick={onScan}
          disabled={scanning}
          className={`
            w-full flex items-center justify-center gap-2 px-4 py-2.5 rounded-lg
            font-medium text-sm transition-all duration-200
            ${scanning
              ? 'bg-cyan-900/40 text-cyan-400 border border-cyan-700/50 cursor-not-allowed'
              : 'bg-cyan-500 hover:bg-cyan-400 text-slate-950 shadow-lg shadow-cyan-500/20 hover:shadow-cyan-400/30'
            }
          `}
        >
          {scanning ? (
            <>
              <Loader2 size={16} className="animate-spin" />
              <span>Scan en cours…</span>
            </>
          ) : (
            <>
              <Radar size={16} />
              <span>Lancer un Scan Réseau</span>
            </>
          )}
        </button>

        {scanning && (
          <div className="mt-2 flex items-center justify-center gap-1.5">
            {[0, 1, 2].map((i) => (
              <span
                key={i}
                className="w-1.5 h-1.5 rounded-full bg-cyan-500 animate-bounce"
                style={{ animationDelay: `${i * 150}ms` }}
              />
            ))}
            <span className="text-xs text-slate-500 ml-1">Découverte réseau…</span>
          </div>
        )}
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-3 py-3 space-y-1">
        <p className="text-xs font-semibold text-slate-600 uppercase tracking-wider px-2 pb-2">
          Navigation
        </p>
        {NAV_ITEMS.map(({ id, label, icon: Icon }) => {
          const isActive = activeTab === id
          return (
            <button
              key={id}
              onClick={() => onTabChange(id)}
              className={`
                w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm
                font-medium transition-all duration-150 group relative
                ${isActive
                  ? 'bg-slate-800 text-white'
                  : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
                }
              `}
            >
              <Icon
                size={17}
                className={isActive ? 'text-cyan-400' : 'text-slate-500 group-hover:text-slate-300'}
              />
              <span className="flex-1 text-left">{label}</span>

              {/* Badge alertes */}
              {id === 'alerts' && alertCount > 0 && (
                <span className="inline-flex items-center justify-center min-w-[20px] h-5 px-1.5 rounded-full bg-red-500 text-white text-xs font-bold leading-none">
                  {alertCount > 99 ? '99+' : alertCount}
                </span>
              )}

              {/* Indicateur actif */}
              {isActive && (
                <span className="absolute left-0 top-1/2 -translate-y-1/2 w-0.5 h-6 bg-cyan-400 rounded-r-full" />
              )}
            </button>
          )
        })}
      </nav>

      {/* Footer */}
      <div className="px-4 py-4 border-t border-slate-800">
        <div className="flex items-center gap-2 text-xs text-slate-600">
          <Activity size={12} className="text-emerald-500" />
          <span>Surveillance active</span>
        </div>
        <p className="text-xs text-slate-700 mt-1">v1.0.0 · Local Network</p>
      </div>
    </aside>
  )
}
