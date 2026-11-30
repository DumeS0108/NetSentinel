import { Loader2, Shield, ShieldCheck, X } from 'lucide-react'
import { useState } from 'react'
import type { Device, DeviceType, DeviceUpdate } from '../../types'
import { sanitizeDisplayText } from '../../utils/sanitize'
import StatusDot from '../ui/StatusDot'

const DEVICE_TYPES: { value: DeviceType; label: string }[] = [
  { value: 'unknown', label: 'Inconnu' },
  { value: 'router',  label: 'Routeur / Switch' },
  { value: 'pc',      label: 'PC / Ordinateur' },
  { value: 'mobile',  label: 'Mobile / Tablette' },
  { value: 'iot',     label: 'IoT / Domotique' },
  { value: 'printer', label: 'Imprimante' },
]

interface EditDeviceModalProps {
  device: Device
  onClose: () => void
  onSave: (data: DeviceUpdate) => Promise<void>
}

export default function EditDeviceModal({ device, onClose, onSave }: EditDeviceModalProps) {
  const [alias, setAlias]       = useState(device.custom_alias ?? '')
  const [dtype, setDtype]       = useState<DeviceType>(device.device_type)
  const [trusted, setTrusted]   = useState(device.is_trusted)
  const [saving, setSaving]     = useState(false)
  const [error, setError]       = useState<string | null>(null)

  const handleSave = async () => {
    setSaving(true)
    setError(null)
    try {
      await onSave({
        custom_alias: alias.trim() || null,
        device_type:  dtype,
        is_trusted:   trusted,
      })
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Erreur inconnue')
      setSaving(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4" onClick={onClose}>
      {/* Backdrop */}
      <div className="absolute inset-0 bg-black/60 backdrop-blur-sm" />

      {/* Modal */}
      <div
        className="relative z-10 w-full max-w-md bg-slate-900 border border-slate-700 rounded-xl shadow-2xl"
        onClick={e => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-start justify-between p-5 border-b border-slate-800">
          <div>
            <h3 className="font-semibold text-white">Modifier l'équipement</h3>
            <p className="text-xs text-slate-500 mt-0.5 font-mono">{device.ip_address} · {device.mac_address}</p>
          </div>
          <button onClick={onClose} className="p-1 rounded text-slate-500 hover:text-white hover:bg-slate-800 transition-all">
            <X size={18} />
          </button>
        </div>

        {/* Content */}
        <div className="p-5 space-y-5">
          {/* Statut (lecture seule) */}
          <div className="flex items-center gap-3 p-3 rounded-lg bg-slate-800/60 border border-slate-700/40">
            <StatusDot online={device.is_online} size="md" showLabel />
            <div className="text-xs text-slate-500">
              {device.vendor && <span className="text-slate-400">{sanitizeDisplayText(device.vendor, 120)}</span>}
              {device.hostname && <span className="ml-2 text-slate-600">· {sanitizeDisplayText(device.hostname, 120)}</span>}
            </div>
          </div>

          {/* Alias */}
          <div>
            <label className="block text-sm font-medium text-slate-300 mb-1.5">
              Nom personnalisé
            </label>
            <input
              type="text"
              value={alias}
              onChange={e => setAlias(e.target.value)}
              placeholder="ex: Box SFR, PC Bureau, NAS..."
              maxLength={100}
              className="
                w-full px-3 py-2.5 rounded-lg bg-slate-800 border border-slate-700
                text-sm text-white placeholder-slate-600
                focus:outline-none focus:border-cyan-500/60 focus:ring-1 focus:ring-cyan-500/20
                transition-all
              "
            />
          </div>

          {/* Type d'appareil */}
          <div>
            <label className="block text-sm font-medium text-slate-300 mb-1.5">
              Type d'appareil
            </label>
            <select
              value={dtype}
              onChange={e => setDtype(e.target.value as DeviceType)}
              className="
                w-full px-3 py-2.5 rounded-lg bg-slate-800 border border-slate-700
                text-sm text-white
                focus:outline-none focus:border-cyan-500/60 focus:ring-1 focus:ring-cyan-500/20
                transition-all appearance-none cursor-pointer
              "
            >
              {DEVICE_TYPES.map(t => (
                <option key={t.value} value={t.value}>{t.label}</option>
              ))}
            </select>
          </div>

          {/* Appareil de confiance */}
          <div
            onClick={() => setTrusted(t => !t)}
            className={`
              flex items-center gap-3 p-4 rounded-lg border cursor-pointer transition-all
              ${trusted
                ? 'bg-emerald-500/10 border-emerald-500/30 hover:bg-emerald-500/15'
                : 'bg-slate-800/60 border-slate-700/40 hover:bg-slate-800'
              }
            `}
          >
            <div className={`p-2 rounded-lg ${trusted ? 'bg-emerald-500/20' : 'bg-slate-700/50'}`}>
              {trusted
                ? <ShieldCheck size={20} className="text-emerald-400" />
                : <Shield size={20} className="text-slate-500" />
              }
            </div>
            <div className="flex-1">
              <p className={`text-sm font-medium ${trusted ? 'text-emerald-300' : 'text-slate-300'}`}>
                Appareil de confiance
              </p>
              <p className="text-xs text-slate-500 mt-0.5">
                {trusted
                  ? 'Hors ligne → alerte INFO générée'
                  : 'Cliquer pour marquer comme fiable'
                }
              </p>
            </div>
            <div className={`
              w-10 h-6 rounded-full transition-all flex items-center
              ${trusted ? 'bg-emerald-500 justify-end' : 'bg-slate-700 justify-start'}
            `}>
              <span className="w-4 h-4 bg-white rounded-full mx-1 shadow-sm" />
            </div>
          </div>

          {error && (
            <p className="text-xs text-red-400 bg-red-500/10 border border-red-500/20 px-3 py-2 rounded-lg">
              {error}
            </p>
          )}
        </div>

        {/* Footer */}
        <div className="flex items-center justify-end gap-3 px-5 pb-5">
          <button
            onClick={onClose}
            className="px-4 py-2 text-sm text-slate-400 hover:text-white transition-colors"
          >
            Annuler
          </button>
          <button
            onClick={handleSave}
            disabled={saving}
            className="
              flex items-center gap-2 px-5 py-2 rounded-lg text-sm font-medium
              bg-cyan-500 hover:bg-cyan-400 text-slate-950
              disabled:opacity-60 disabled:cursor-not-allowed transition-all
            "
          >
            {saving && <Loader2 size={14} className="animate-spin" />}
            Enregistrer
          </button>
        </div>
      </div>
    </div>
  )
}
