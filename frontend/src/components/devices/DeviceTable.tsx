import { Network, Search } from 'lucide-react'
import { useState } from 'react'
import type { Device, DeviceUpdate } from '../../types'
import DeviceRow from './DeviceRow'

type Filter = 'all' | 'online' | 'unknown'

const FILTERS: { id: Filter; label: string }[] = [
  { id: 'all',     label: 'Tous' },
  { id: 'online',  label: 'En ligne' },
  { id: 'unknown', label: 'Inconnus' },
]

interface DeviceTableProps {
  devices: Device[]
  loading: boolean
  onUpdate: (id: number, data: DeviceUpdate) => Promise<void>
}

export default function DeviceTable({ devices, loading, onUpdate }: DeviceTableProps) {
  const [search,    setSearch]    = useState('')
  const [filter,    setFilter]    = useState<Filter>('all')

  const filtered = devices.filter(d => {
    const matchFilter =
      filter === 'all'    ? true :
      filter === 'online' ? d.is_online :
      filter === 'unknown'? !d.is_trusted : true

    if (!matchFilter) return false
    if (!search.trim()) return true

    const q = search.toLowerCase()
    return (
      d.ip_address.includes(q) ||
      d.mac_address.toLowerCase().includes(q) ||
      (d.hostname?.toLowerCase().includes(q) ?? false) ||
      (d.custom_alias?.toLowerCase().includes(q) ?? false) ||
      (d.vendor?.toLowerCase().includes(q) ?? false)
    )
  })

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900 overflow-hidden">
      {/* Toolbar */}
      <div className="flex flex-wrap items-center gap-3 p-4 border-b border-slate-800">
        {/* Recherche */}
        <div className="relative flex-1 min-w-[200px]">
          <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" />
          <input
            type="text"
            value={search}
            onChange={e => setSearch(e.target.value)}
            placeholder="Rechercher IP, MAC, nom, constructeur…"
            className="
              w-full pl-9 pr-3 py-2 rounded-lg bg-slate-800 border border-slate-700
              text-sm text-slate-200 placeholder-slate-600
              focus:outline-none focus:border-cyan-500/50 focus:ring-1 focus:ring-cyan-500/20
              transition-all
            "
          />
        </div>

        {/* Filtres */}
        <div className="flex gap-1">
          {FILTERS.map(f => (
            <button
              key={f.id}
              onClick={() => setFilter(f.id)}
              className={`
                px-3 py-2 rounded-lg text-xs font-medium transition-all
                ${filter === f.id
                  ? 'bg-cyan-500/20 text-cyan-400 border border-cyan-500/30'
                  : 'text-slate-500 hover:text-slate-300 hover:bg-slate-800'
                }
              `}
            >
              {f.label}
            </button>
          ))}
        </div>

        <span className="text-xs text-slate-600 ml-auto">
          {filtered.length} / {devices.length} équipements
        </span>
      </div>

      {/* Table */}
      {loading ? (
        <div className="flex items-center justify-center py-16 text-slate-600 text-sm">
          <div className="flex items-center gap-2">
            <span className="w-4 h-4 border-2 border-slate-600 border-t-cyan-500 rounded-full animate-spin" />
            Chargement…
          </div>
        </div>
      ) : filtered.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-16 text-slate-600">
          <Network size={32} className="mb-3 opacity-30" />
          <p className="text-sm">Aucun équipement trouvé</p>
          {devices.length === 0 && (
            <p className="text-xs mt-1 text-slate-700">Lancez un scan pour découvrir le réseau</p>
          )}
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-slate-800">
                {['', 'IP', 'Alias / Hostname', 'Adresse MAC', 'Constructeur', 'Type', 'Ports ouverts', 'Confiance', ''].map((h, i) => (
                  <th
                    key={i}
                    className={`
                      px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider
                      ${i === 3 ? 'hidden lg:table-cell' : ''}
                      ${i === 4 ? 'hidden xl:table-cell' : ''}
                      ${i === 5 ? 'hidden md:table-cell' : ''}
                    `}
                  >
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {filtered.map(device => (
                <DeviceRow key={device.id} device={device} onUpdate={onUpdate} />
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
