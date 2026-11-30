import {
  AlertTriangle,
  BarChart3,
  BellRing,
  Cpu,
  Loader2,
  PieChart as PieChartIcon,
  ShieldAlert,
  ShieldOff,
  Wifi,
} from 'lucide-react'
import AttackerIpsChart from '../components/dashboard/AttackerIpsChart'
import DeviceTypesChart from '../components/dashboard/DeviceTypesChart'
import RecentAlerts from '../components/dashboard/RecentAlerts'
import KpiCard from '../components/ui/KpiCard'
import { useDashboard } from '../hooks/useDashboard'
import type { TabId } from '../types'

interface DashboardPageProps {
  refreshKey: number
  onNavigate: (tab: TabId) => void
}

export default function DashboardPage({ refreshKey, onNavigate }: DashboardPageProps) {
  const { stats, loading, error } = useDashboard(refreshKey)

  if (loading && !stats) {
    return (
      <div className="flex items-center justify-center h-64 text-slate-500 gap-2 text-sm">
        <Loader2 size={18} className="animate-spin text-cyan-400" />
        Chargement de la supervision…
      </div>
    )
  }

  if (error && !stats) {
    return (
      <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-6 text-sm text-red-400">
        Impossible de charger les métriques du tableau de bord : {error}
      </div>
    )
  }

  if (!stats) return null

  return (
    <div className="space-y-6">
      {/* 4 KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <KpiCard
          label="Appareils en ligne"
          value={`${stats.devices_online} / ${stats.devices_total}`}
          icon={Wifi}
          iconColor="text-emerald-400"
          iconBg="bg-emerald-500/10"
          sublabel="Équipements actifs sur le LAN"
        />

        <KpiCard
          label="Non approuvés"
          value={stats.devices_untrusted}
          icon={ShieldOff}
          iconColor={stats.devices_untrusted > 0 ? 'text-amber-400' : 'text-slate-400'}
          iconBg={stats.devices_untrusted > 0 ? 'bg-amber-500/10' : 'bg-slate-800'}
          sublabel="Appareils avec confiance = False"
        />

        <KpiCard
          label="Alertes actives"
          value={stats.active_alerts}
          icon={BellRing}
          iconColor={stats.active_alerts > 0 ? 'text-red-400' : 'text-cyan-400'}
          iconBg={stats.active_alerts > 0 ? 'bg-red-500/10' : 'bg-cyan-500/10'}
          sublabel="Alertes non résolues"
          highlight={stats.active_alerts > 0}
        />

        <KpiCard
          label="Tentatives d'intrusion"
          value={stats.total_intrusion_attempts}
          icon={ShieldAlert}
          iconColor="text-rose-400"
          iconBg="bg-rose-500/10"
          sublabel="Échecs détectés dans les logs"
        />
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Top 5 IPs agressives */}
        <div className="lg:col-span-7 rounded-xl border border-slate-800 bg-slate-900 p-5">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-2">
              <BarChart3 size={17} className="text-red-400" />
              <h3 className="text-sm font-semibold text-white">
                Top 5 des IPs les plus agressives (Logs)
              </h3>
            </div>
            <button
              onClick={() => onNavigate('logs')}
              className="text-xs text-slate-500 hover:text-cyan-400 transition-colors"
            >
              Analyser logs →
            </button>
          </div>
          <AttackerIpsChart data={stats.top_attacker_ips} />
        </div>

        {/* Répartition équipements */}
        <div className="lg:col-span-5 rounded-xl border border-slate-800 bg-slate-900 p-5">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-2">
              <PieChartIcon size={17} className="text-cyan-400" />
              <h3 className="text-sm font-semibold text-white">
                Répartition des équipements
              </h3>
            </div>
            <button
              onClick={() => onNavigate('devices')}
              className="text-xs text-slate-500 hover:text-cyan-400 transition-colors"
            >
              Inventaire →
            </button>
          </div>
          <DeviceTypesChart data={stats.device_type_distribution} />
        </div>
      </div>

      {/* 5 dernières alertes critiques */}
      <div className="rounded-xl border border-slate-800 bg-slate-900 p-5">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2">
            <AlertTriangle size={17} className="text-red-400" />
            <h3 className="text-sm font-semibold text-white">
              Dernières alertes critiques actives
            </h3>
          </div>
          <span className="text-xs text-slate-500 flex items-center gap-1.5">
            <Cpu size={12} />
            Surveillance temps réel
          </span>
        </div>
        <RecentAlerts
          alerts={stats.recent_critical_alerts}
          onViewAll={() => onNavigate('alerts')}
        />
      </div>
    </div>
  )
}
