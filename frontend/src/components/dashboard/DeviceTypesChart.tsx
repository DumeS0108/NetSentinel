import { Cell, Legend, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts'
import type { DeviceTypeCount } from '../../types'

const TYPE_CONFIG: Record<string, { label: string; color: string }> = {
  router:  { label: 'Routeur',     color: '#06b6d4' },
  pc:      { label: 'PC',          color: '#3b82f6' },
  mobile:  { label: 'Mobile',      color: '#a855f7' },
  iot:     { label: 'IoT',         color: '#f59e0b' },
  printer: { label: 'Imprimante',  color: '#10b981' },
  unknown: { label: 'Inconnu',     color: '#475569' },
}

function CustomTooltip({ active, payload }: any) {
  if (!active || !payload?.length) return null
  const { name, value } = payload[0]
  const cfg = TYPE_CONFIG[name] || { label: name, color: '#fff' }
  return (
    <div className="bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 shadow-xl">
      <p className="text-xs text-slate-400">{cfg.label}</p>
      <p className="text-sm font-bold text-white mt-0.5">{value} appareil{value > 1 ? 's' : ''}</p>
    </div>
  )
}

function CustomLegend({ payload }: any) {
  return (
    <ul className="flex flex-wrap justify-center gap-x-4 gap-y-1 mt-2">
      {payload?.map((entry: any) => {
        const cfg = TYPE_CONFIG[entry.value] || { label: entry.value, color: entry.color }
        return (
          <li key={entry.value} className="flex items-center gap-1.5 text-xs text-slate-400">
            <span className="w-2.5 h-2.5 rounded-full flex-shrink-0" style={{ backgroundColor: cfg.color }} />
            {cfg.label}
          </li>
        )
      })}
    </ul>
  )
}

interface DeviceTypesChartProps {
  data: DeviceTypeCount[]
}

export default function DeviceTypesChart({ data }: DeviceTypesChartProps) {
  if (!data.length) {
    return (
      <div className="flex items-center justify-center h-48 text-slate-600 text-sm">
        Aucun équipement découvert
      </div>
    )
  }

  const chartData = data.map(d => ({
    name:  d.type,
    value: d.count,
    color: TYPE_CONFIG[d.type]?.color ?? '#475569',
  }))

  return (
    <ResponsiveContainer width="100%" height={220}>
      <PieChart>
        <Pie
          data={chartData}
          cx="50%"
          cy="45%"
          innerRadius={55}
          outerRadius={85}
          dataKey="value"
          nameKey="name"
          paddingAngle={3}
          strokeWidth={0}
        >
          {chartData.map((entry, i) => (
            <Cell key={i} fill={entry.color} />
          ))}
        </Pie>
        <Tooltip content={<CustomTooltip />} />
        <Legend content={<CustomLegend />} />
      </PieChart>
    </ResponsiveContainer>
  )
}
