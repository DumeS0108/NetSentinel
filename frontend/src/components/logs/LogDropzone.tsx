import { FileText, FlaskConical, Loader2, Upload } from 'lucide-react'
import { useRef, useState } from 'react'

const MAX_FILE_SIZE_MB = 5
const MAX_FILE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024
const ALLOWED_EXTENSIONS = ['.log', '.txt']

interface LogDropzoneProps {
  uploading: boolean
  error: string | null
  onUploadFile: (file: File) => Promise<void>
  onLoadSample: () => Promise<void>
}

export default function LogDropzone({
  uploading,
  error,
  onUploadFile,
  onLoadSample,
}: LogDropzoneProps) {
  const [dragging, setDragging] = useState(false)
  const [localError, setLocalError] = useState<string | null>(null)
  const inputRef = useRef<HTMLInputElement>(null)

  const validateFile = (file: File): string | null => {
    const lower = file.name.toLowerCase()
    const validExt = ALLOWED_EXTENSIONS.some(ext => lower.endsWith(ext))
    if (!validExt) {
      return `Extension non autorisée. Fichiers acceptés : ${ALLOWED_EXTENSIONS.join(', ')}`
    }
    if (file.size === 0) {
      return 'Le fichier sélectionné est vide.'
    }
    if (file.size > MAX_FILE_BYTES) {
      return `Fichier trop volumineux (${(file.size / (1024 * 1024)).toFixed(1)} Mo). Limite : ${MAX_FILE_SIZE_MB} Mo.`
    }
    return null
  }

  const handleFiles = async (files: FileList | null) => {
    if (!files || files.length === 0 || uploading) return
    const file = files[0]
    const validationError = validateFile(file)
    if (validationError) {
      setLocalError(validationError)
      if (inputRef.current) inputRef.current.value = ''
      return
    }
    setLocalError(null)
    await onUploadFile(file)
    if (inputRef.current) inputRef.current.value = ''
  }

  const handleDrop = async (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault()
    e.stopPropagation()
    setDragging(false)
    await handleFiles(e.dataTransfer.files)
  }

  const displayedError = localError || error

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900 p-5 space-y-4">
      <div
        onDragOver={(e) => {
          e.preventDefault()
          setDragging(true)
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        onClick={() => !uploading && inputRef.current?.click()}
        className={`
          relative flex flex-col items-center justify-center rounded-xl border-2 border-dashed
          px-6 py-10 text-center transition-all cursor-pointer
          ${dragging
            ? 'border-cyan-400 bg-cyan-500/10'
            : 'border-slate-700 bg-slate-950/50 hover:border-slate-600 hover:bg-slate-800/30'
          }
          ${uploading ? 'pointer-events-none opacity-70' : ''}
        `}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".log,.txt"
          className="hidden"
          onChange={(e) => handleFiles(e.target.files)}
        />

        <div className="p-3 rounded-xl bg-slate-800/80 border border-slate-700 mb-3">
          {uploading ? (
            <Loader2 size={24} className="text-cyan-400 animate-spin" />
          ) : (
            <Upload size={24} className={dragging ? 'text-cyan-400' : 'text-slate-400'} />
          )}
        </div>

        <p className="text-sm font-medium text-slate-200">
          {uploading
            ? 'Analyse du fichier log en cours…'
            : 'Glissez-déposez un fichier log ici, ou cliquez pour parcourir'}
        </p>
        <p className="text-xs text-slate-500 mt-1 flex items-center gap-1.5">
          <FileText size={12} />
          Formats supportés : <span className="font-mono text-slate-400">.log</span>,{' '}
          <span className="font-mono text-slate-400">.txt</span> (auth.log, SSH, UFW, Apache/Nginx — max {MAX_FILE_SIZE_MB} Mo)
        </p>
      </div>

      {/* Action rapide : charger un log d'exemple */}
      <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
        <p className="text-xs text-slate-500">
          Vous n&apos;avez pas de fichier log sous la main ? Testez immédiatement l&apos;analyseur avec une attaque SSH simulée.
        </p>
        <button
          type="button"
          onClick={() => {
            setLocalError(null)
            onLoadSample()
          }}
          disabled={uploading}
          className="
            inline-flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-medium
            bg-amber-500/10 text-amber-300 border border-amber-500/30
            hover:bg-amber-500/20 transition-all
            disabled:opacity-50 disabled:cursor-not-allowed
          "
        >
          {uploading ? <Loader2 size={14} className="animate-spin" /> : <FlaskConical size={14} />}
          Charger un fichier de log d&apos;exemple
        </button>
      </div>

      {displayedError && (
        <div className="rounded-lg bg-red-500/10 border border-red-500/30 px-4 py-2.5 text-xs text-red-400">
          {displayedError}
        </div>
      )}
    </div>
  )
}
