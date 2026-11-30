import { Edit3, Loader2, Shield, ShieldCheck } from 'lucide-react'
import { useState } from 'react'
import type { Device, DeviceUpdate } from '../../types'
import { sanitizeDisplayText } from '../../utils/sanitize'
import { PortBadge } from '../ui/Badge'
import StatusDot from '../ui/StatusDot'
import EditDeviceModal from './EditDeviceModal'

const TYPE_LABEL: Record<string, string> = {
  router: 'Routeur', pc: 'PC', mobile: 'Mobile',
  iot: 'IoT', printer: 'Imprimante', unknown: '—',
}

interface DeviceRowProps {
  device: Device
  onUpdate: (id: number, data: DeviceUpdate) => Promise<void>
}

export default function DeviceRow({ device, onUpdate }: DeviceRowProps) {
  const [editing, setEditing] = useState(false)
  const [togglingTrust, setTogglingTrust] = useState(false)

  const handleToggleTrust = async () => {
    if (togglingTrust) return
    setTogglingTrust(true)
    try {
      await onUpdate(device.id, { is_trusted: !device.is_trusted })
    } finally {
      setTogglingTrust(false)
    }
  }

  return (
    <>
      <tr className={`
        border-b border-slate-800/60 transition-colors
        ${device.is_online ? 'hover:bg-slate-800/30' : 'opacity-60 hover:bg-slate-800/20'}
      `}>
        {/* Statut */}
        <td className="px-4 py-3 w-10">
          <StatusDot online={device.is_online} size="sm" />
        </td>

        {/* IP */}
        <td className="px-4 py-3">
          <span className="font-mono text-sm text-slate-200">{device.ip_address}</span>
        </td>

        {/* Alias/Hostname */}
        <td className="px-4 py-3 max-w-[160px]">
          <div className="truncate">
            {device.custom_alias ? (
              <span className="text-sm text-white font-medium">{sanitizeDisplayText(device.custom_alias, 100)}</span>
            ) : device.hostname ? (
              <span className="text-sm text-slate-300">{sanitizeDisplayText(device.hostname, 120)}</span>
            ) : (
              <span className="text-sm text-slate-600 italic">Sans nom</span>
            )}
          </div>
        </td>

        {/* MAC */}
        <td className="px-4 py-3 hidden lg:table-cell">
          <span className="font-mono text-xs text-slate-400">{device.mac_address}</span>
        </td>

        {/* Constructeur */}
        <td className="px-4 py-3 hidden xl:table-cell">
          <span className="text-sm text-slate-400 truncate max-w-[140px] block">
            {sanitizeDisplayText(device.vendor, 120) || '—'}
          </span>
        </td>

        {/* Type */}
        <td className="px-4 py-3 hidden md:table-cell">
          <span className="text-xs text-slate-500 bg-slate-800 px-2 py-1 rounded">
            {TYPE_LABEL[device.device_type] || device.device_type}
          </span>
        </td>

        {/* Ports ouverts */}
        <td className="px-4 py-3">
          <div className="flex flex-wrap gap-1 max-w-[200px]">
            {device.open_ports.length === 0 ? (
              <span className="text-xs text-slate-700">—</span>
            ) : (
              device.open_ports.slice(0, 5).map(p => (
                <PortBadge key={p} port={p} />
              ))
            )}
            {device.open_ports.length > 5 && (
              <span className="text-xs text-slate-600">+{device.open_ports.length - 5}</span>
            )}
          </div>
        </td>

        {/* Confiance */}
        <td className="px-4 py-3 text-center">
          <button
            onClick={handleToggleTrust}
            disabled={togglingTrust}
            title={
              device.is_trusted
                ? 'Appareil de confiance (cliquer pour révoquer)'
                : 'Non approuvé (cliquer pour approuver)'
            }
            className="p-1.5 rounded-md hover:bg-slate-800 transition-all inline-flex items-center justify-center disabled:opacity-50"
          >
            {togglingTrust ? (
              <Loader2 size={16} className="animate-spin text-slate-400" />
            ) : device.is_trusted ? (
              <ShieldCheck size={17} className="text-emerald-400" />
            ) : (
              <Shield size={17} className="text-slate-600 hover:text-slate-400" />
            )}
          </button>
        </td>

        {/* Actions */}
        <td className="px-4 py-3 text-right">
          <button
            onClick={() => setEditing(true)}
            className="p-1.5 rounded-md text-slate-500 hover:text-cyan-400 hover:bg-slate-800 transition-all"
            title="Modifier"
          >
            <Edit3 size={14} />
          </button>
        </td>
      </tr>

      {editing && (
        <EditDeviceModal
          device={device}
          onClose={() => setEditing(false)}
          onSave={async (data) => {
            await onUpdate(device.id, data)
            setEditing(false)
          }}
        />
      )}
    </>
  )
}
