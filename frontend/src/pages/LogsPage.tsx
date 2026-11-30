import { Clock, FileText, History, Loader2 } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { api } from '../api/client'
import LogDropzone from '../components/logs/LogDropzone'
import LogReportCard from '../components/logs/LogReportCard'
import type { LogReport } from '../types'

interface LogsPageProps {
  onReportCreated: () => void
}

export default function LogsPage({ onReportCreated }: LogsPageProps) {
  const [reports, setReports]       = useState<LogReport[]>([])
  const [selected, setSelected]     = useState<LogReport | null>(null)
  const [loading, setLoading]       = useState(false)
  const [uploading, setUploading]   = useState(false)
  const [error, setError]           = useState<string | null>(null)

  const fetchReports = useCallback(async () => {
    setLoading(true)
    try {
      const data = await api.logs.reports()
      setReports(data)
      setSelected(prev => prev ?? data[0] ?? null)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Erreur lors du chargement des rapports')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchReports()
  }, [fetchReports])

  const handleUploadFile = async (file: File) => {
    setUploading(true)
    setError(null)
    try {
      const report = await api.logs.upload(file)
      setReports(prev => [report, ...prev])
      setSelected(report)
      onReportCreated()
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Erreur lors de l\'analyse du fichier')
    } finally {
      setUploading(false)
    }
  }

  const handleLoadSample = async () => {
    setUploading(true)
    setError(null)
    try {
      const sampleText = await api.logs.sample()
      const file = new File([sampleText], 'sample_auth.log', { type: 'text/plain' })
      const report = await api.logs.upload(file)
      setReports(prev => [report, ...prev])
      setSelected(report)
      onReportCreated()
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Erreur lors du chargement du log d\'exemple')
    } finally {
      setUploading(false)
    }
  }

  return (
    <div className="space-y-6">
      {/* Zone Drag & Drop + bouton exemple */}
      <LogDropzone
        uploading={uploading}
        error={error}
        onUploadFile={handleUploadFile}
        onLoadSample={handleLoadSample}
      />

      {/* Historique + Rapport actif */}
      {loading && reports.length === 0 ? (
        <div className="flex items-center justify-center py-12 text-slate-500 gap-2 text-sm">
          <Loader2 size={16} className="animate-spin text-cyan-400" />
          Chargement des rapports…
        </div>
      ) : reports.length > 0 ? (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Liste historique des rapports */}
          <div className="lg:col-span-4 rounded-xl border border-slate-800 bg-slate-900 p-4 space-y-2 self-start">
            <div className="flex items-center gap-2 pb-2 border-b border-slate-800">
              <History size={15} className="text-cyan-400" />
              <h3 className="text-sm font-semibold text-white">
                Historique des analyses ({reports.length})
              </h3>
            </div>

            <div className="space-y-1.5 max-h-[500px] overflow-y-auto pr-1">
              {reports.map(r => {
                const isSelected = selected?.id === r.id
                return (
                  <button
                    key={r.id}
                    onClick={() => setSelected(r)}
                    className={`
                      w-full text-left p-3 rounded-lg border transition-all
                      ${isSelected
                        ? 'bg-slate-800 border-cyan-500/40'
                        : 'bg-slate-950/40 border-slate-800/80 hover:bg-slate-800/40'
                      }
                    `}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-mono font-medium text-white truncate flex items-center gap-1.5">
                        <FileText size={12} className={isSelected ? 'text-cyan-400' : 'text-slate-500'} />
                        {r.filename}
                      </span>
                      {r.failed_logins_count > 0 && (
                        <span className="text-[10px] font-bold px-1.5 py-0.5 rounded bg-red-500/15 text-red-400 border border-red-500/20">
                          {r.failed_logins_count} échecs
                        </span>
                      )}
                    </div>
                    <div className="flex items-center justify-between mt-1.5 text-[11px] text-slate-500">
                      <span className="flex items-center gap-1">
                        <Clock size={10} />
                        {new Date(r.uploaded_at).toLocaleString('fr-FR', {
                          day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit',
                        })}
                      </span>
                      <span>{r.total_lines} lignes</span>
                    </div>
                  </button>
                )
              })}
            </div>
          </div>

          {/* Rapport sélectionné */}
          <div className="lg:col-span-8">
            {selected && <LogReportCard report={selected} />}
          </div>
        </div>
      ) : (
        <div className="rounded-xl border border-slate-800 bg-slate-900 p-12 text-center text-slate-500 text-sm">
          Aucun rapport d&apos;analyse disponible. Importez un fichier log ou chargez l&apos;exemple ci-dessus.
        </div>
      )}
    </div>
  )
}
