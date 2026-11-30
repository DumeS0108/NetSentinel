interface StatusDotProps {
  online: boolean
  size?: 'sm' | 'md' | 'lg'
  showLabel?: boolean
}

const SIZES = {
  sm: 'w-2 h-2',
  md: 'w-2.5 h-2.5',
  lg: 'w-3 h-3',
}

export default function StatusDot({ online, size = 'md', showLabel = false }: StatusDotProps) {
  return (
    <span className="inline-flex items-center gap-1.5">
      <span className="relative flex">
        <span
          className={`
            ${SIZES[size]} rounded-full flex-shrink-0
            ${online ? 'bg-emerald-500' : 'bg-slate-600'}
          `}
        />
        {online && (
          <span
            className={`
              absolute inline-flex ${SIZES[size]} rounded-full
              bg-emerald-400 opacity-75 animate-ping
            `}
          />
        )}
      </span>
      {showLabel && (
        <span className={`text-xs font-medium ${online ? 'text-emerald-400' : 'text-slate-500'}`}>
          {online ? 'En ligne' : 'Hors ligne'}
        </span>
      )}
    </span>
  )
}
