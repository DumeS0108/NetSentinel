import type { LucideIcon } from 'lucide-react'

interface KpiCardProps {
  label: string
  value: number | string
  icon: LucideIcon
  iconColor?: string
  iconBg?: string
  sublabel?: string
  highlight?: boolean
}

export default function KpiCard({
  label,
  value,
  icon: Icon,
  iconColor = 'text-cyan-400',
  iconBg = 'bg-cyan-500/10',
  sublabel,
  highlight = false,
}: KpiCardProps) {
  return (
    <div
      className={`
        relative overflow-hidden rounded-xl border p-5
        bg-slate-900 transition-all duration-200
        ${highlight
          ? 'border-red-500/40 shadow-lg shadow-red-500/5'
          : 'border-slate-800 hover:border-slate-700'
        }
      `}
    >
      {/* Gradient décoratif */}
      {highlight && (
        <div className="absolute inset-0 bg-gradient-to-br from-red-500/5 to-transparent pointer-events-none" />
      )}

      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm text-slate-400 font-medium">{label}</p>
          <p className={`text-3xl font-bold mt-1 tracking-tight ${highlight ? 'text-red-400' : 'text-white'}`}>
            {value}
          </p>
          {sublabel && (
            <p className="text-xs text-slate-500 mt-1">{sublabel}</p>
          )}
        </div>
        <div className={`p-2.5 rounded-lg ${iconBg} flex-shrink-0`}>
          <Icon size={22} className={iconColor} />
        </div>
      </div>
    </div>
  )
}
