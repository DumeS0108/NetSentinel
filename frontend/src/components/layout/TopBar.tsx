import { useEffect, useState } from 'react'
import { Activity, Clock, WifiOff } from 'lucide-react'
import { api } from '../../api/client'
import type { TabId } from '../../types'

const TAB_LABELS: Record<TabId, string> = {
  dashboard: 'Vue d\'ensemble',
  devices:   'Inventaire Réseau',
  alerts:    'Centre d\'Alertes',
  logs:      'Analyseur de Logs',
}

function formatTime(iso: string): string {
  return new Date(iso).toLocaleTimeString('fr-FR', {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  })
}

interface TopBarProps {
  activeTab: TabId
  scanning: boolean
  lastScanTime: string | null
}

export default function TopBar({ activeTab, scanning, lastScanTime }: TopBarProps) {
  const [now, setNow] = useState(new Date())
  const [backendOk, setBackendOk] = useState<boolean | null>(null)

  // Horloge temps réel
  useEffect(() => {
    const t = setInterval(() => setNow(new Date()), 1000)
    return () => clearInterval(t)
  }, [])

  // Vérification périodique du backend
  useEffect(() => {
    const check = async () => {
      try {
        await api.health()
        setBackendOk(true)
      } catch {
        setBackendOk(false)
      }
    }
    check()
    const t = setInterval(check, 15000)
    return () => clearInterval(t)
  }, [])

  return (
    <header className="flex-shrink-0 h-14 flex items-center justify-between px-6 bg-slate-900/80 backdrop-blur border-b border-slate-800">
      {/* Titre de la page */}
      <div>
        <h2 className="font-semibold text-white text-base leading-none">
          {TAB_LABELS[activeTab]}
        </h2>
        {lastScanTime && (
          <p className="text-xs text-slate-500 mt-0.5">
            Dernier scan : {formatTime(lastScanTime)}
          </p>
        )}
      </div>

      {/* Indicateurs droite */}
      <div className="flex items-center gap-5">
        {/* Scan en cours */}
        {scanning && (
          <div className="flex items-center gap-1.5 text-xs text-cyan-400">
            <span className="w-1.5 h-1.5 rounded-full bg-cyan-400 animate-pulse" />
            <span>Scan actif</span>
          </div>
        )}

        {/* Statut Backend */}
        <div className="flex items-center gap-1.5 text-xs">
          {backendOk === null && (
            <span className="text-slate-500">Connexion…</span>
          )}
          {backendOk === true && (
            <>
              <Activity size={12} className="text-emerald-500" />
              <span className="text-slate-400">Backend connecté</span>
            </>
          )}
          {backendOk === false && (
            <>
              <WifiOff size={12} className="text-red-400" />
              <span className="text-red-400">Backend hors ligne</span>
            </>
          )}
        </div>

        {/* Séparateur */}
        <div className="w-px h-5 bg-slate-800" />

        {/* Horloge */}
        <div className="flex items-center gap-1.5 text-xs text-slate-400 font-mono">
          <Clock size={12} className="text-slate-600" />
          <span>
            {now.toLocaleTimeString('fr-FR', {
              hour: '2-digit',
              minute: '2-digit',
              second: '2-digit',
            })}
          </span>
        </div>
      </div>
    </header>
  )
}
