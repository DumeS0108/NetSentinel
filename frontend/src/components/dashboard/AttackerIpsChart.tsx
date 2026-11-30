import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import type { AttackerIp } from '../../types'

interface AttackerIpsChartProps {
  data: AttackerIp[]
}

const COLORS = ['#ef4444', '#f97316', '#f59e0b', '#eab308', '#a3e635']

function CustomTooltip({ active, payload }: any) {
  if (!active || !payload?.length) return null
  return (
    <div className="bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 shadow-xl">
      <p className="text-xs text-slate-400 font-mono">{payload[0]?.payload?.ip}</p>
      <p className="text-sm font-bold text-red-400 mt-0.5">
        {payload[0]?.value} tentatives
      </p>
    </div>
  )
}

export default function AttackerIpsChart({ data }: AttackerIpsChartProps) {
  if (!data.length) {
    return (
      <div className="flex flex-col items-center justify-center h-48 text-slate-600">
        <span className="text-sm">Aucune donnée</span>
        <span className="text-xs mt-1">Analysez un fichier log pour voir les attaquants</span>
      </div>
    )
  }

  return (
    <ResponsiveContainer width="100%" height={200}>
      <BarChart data={data} margin={{ top: 5, right: 10, bottom: 40, left: 0 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
        <XAxis
          dataKey="ip"
          tick={{ fill: '#64748b', fontSize: 10, fontFamily: 'monospace' }}
          angle={-30}
          textAnchor="end"
          interval={0}
        />
        <YAxis
          tick={{ fill: '#64748b', fontSize: 11 }}
          allowDecimals={false}
          width={30}
        />
        <Tooltip content={<CustomTooltip />} cursor={{ fill: 'rgba(255,255,255,0.03)' }} />
        <Bar dataKey="count" radius={[4, 4, 0, 0]} maxBarSize={40}>
          {data.map((_, index) => (
            <Cell key={index} fill={COLORS[index % COLORS.length]} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  )
}
