import { AlertOctagon, Clock, FileCode2, ShieldAlert, Skull } from 'lucide-react'
import type { LogReport } from '../../types'
import { sanitizeDisplayText } from '../../utils/sanitize'
import CriticalLinesViewer from './CriticalLinesViewer'

function formatDate(iso: string): string {
  return new Date(iso).toLocaleString('fr-FR', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

interface LogReportCardProps {
  report: LogReport
}

export default function LogReportCard({ report }: LogReportCardProps) {
  const maxAttempts = report.top_attacker_ips[0]?.count || 1

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-5">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-slate-800">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-lg bg-cyan-500/10 border border-cyan-500/20">
            <FileCode2 size={20} className="text-cyan-400" />
          </div>
          <div>
            <h3 className="font-semibold text-white font-mono text-sm">{sanitizeDisplayText(report.filename, 120)}</h3>
            <p className="text-xs text-slate-500 flex items-center gap-1.5 mt-0.5">
              <Clock size={11} />
              Analysé le {formatDate(report.uploaded_at)}
            </p>
          </div>
        </div>

        {/* Mini stats pills */}
        <div className="flex flex-wrap gap-2">
          <div className="px-3 py-1.5 rounded-lg bg-slate-800 border border-slate-700 text-xs">
            <span className="text-slate-400">Lignes : </span>
            <span className="font-bold text-white">{report.total_lines}</span>
          </div>
          <div className="px-3 py-1.5 rounded-lg bg-amber-500/10 border border-amber-500/30 text-xs flex items-center gap-1.5">
            <ShieldAlert size={13} className="text-amber-400" />
            <span className="text-amber-300">Échecs Auth : </span>
            <span className="font-bold text-amber-200">{report.failed_logins_count}</span>
          </div>
          <div className="px-3 py-1.5 rounded-lg bg-red-500/10 border border-red-500/30 text-xs flex items-center gap-1.5">
            <AlertOctagon size={13} className="text-red-400" />
            <span className="text-red-300">Erreurs Critiques : </span>
            <span className="font-bold text-red-200">{report.critical_errors_count}</span>
          </div>
        </div>
      </div>

      {/* Tableau des IPs sources suspectes */}
      <div>
        <div className="flex items-center gap-2 mb-3">
          <Skull size={15} className="text-red-400" />
          <h4 className="text-sm font-semibold text-slate-200">
            Adresses IP Sources Suspectes
          </h4>
        </div>

        {report.top_attacker_ips.length === 0 ? (
          <p className="text-xs text-slate-600 bg-slate-950/60 border border-slate-800 rounded-lg px-4 py-3">
            Aucune IP malveillante détectée dans ce fichier.
          </p>
        ) : (
          <div className="overflow-x-auto rounded-lg border border-slate-800 bg-slate-950/40">
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b border-slate-800 text-slate-500 uppercase tracking-wider">
                  <th className="px-4 py-2.5 text-left font-semibold">#</th>
                  <th className="px-4 py-2.5 text-left font-semibold">Adresse IP Source</th>
                  <th className="px-4 py-2.5 text-left font-semibold">Tentatives</th>
                  <th className="px-4 py-2.5 text-left font-semibold w-1/3">Intensité</th>
                  <th className="px-4 py-2.5 text-right font-semibold">Statut</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {report.top_attacker_ips.map((entry, idx) => {
                  const pct = Math.round((entry.count / maxAttempts) * 100)
                  const isBruteForce = entry.count > 5
                  return (
                    <tr key={entry.ip} className="hover:bg-slate-800/30">
                      <td className="px-4 py-2.5 text-slate-500 font-mono">{idx + 1}</td>
                      <td className="px-4 py-2.5 font-mono text-slate-200 font-medium">
                        {entry.ip}
                      </td>
                      <td className="px-4 py-2.5 font-bold text-red-400">{entry.count}</td>
                      <td className="px-4 py-2.5">
                        <div className="w-full h-1.5 bg-slate-800 rounded-full overflow-hidden">
                          <div
                            className={`h-full rounded-full ${isBruteForce ? 'bg-red-500' : 'bg-amber-500'}`}
                            style={{ width: `${pct}%` }}
                          />
                        </div>
                      </td>
                      <td className="px-4 py-2.5 text-right">
                        {isBruteForce ? (
                          <span className="px-2 py-0.5 rounded bg-red-500/15 text-red-400 border border-red-500/30 font-semibold">
                            BRUTE-FORCE
                          </span>
                        ) : (
                          <span className="px-2 py-0.5 rounded bg-amber-500/15 text-amber-400 border border-amber-500/30 font-semibold">
                            SUSPECT
                          </span>
                        )}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Console lignes critiques */}
      <CriticalLinesViewer events={report.parsed_events} />
    </div>
  )
}
