interface BadgeProps {
  children: React.ReactNode
  variant?: 'default' | 'sensitive' | 'safe' | 'warning' | 'info'
  size?: 'sm' | 'xs'
}

const VARIANTS = {
  default:   'bg-slate-700/60 text-slate-300 border-slate-600/40',
  sensitive: 'bg-red-500/15 text-red-400 border-red-500/30',
  safe:      'bg-emerald-500/15 text-emerald-400 border-emerald-500/30',
  warning:   'bg-amber-500/15 text-amber-400 border-amber-500/30',
  info:      'bg-cyan-500/15 text-cyan-400 border-cyan-500/30',
}

const SENSITIVE_PORTS = new Set([21, 22, 23, 445, 3389])
const SAFE_PORTS      = new Set([80, 443, 8080, 8443])

export function PortBadge({ port }: { port: number }) {
  const variant = SENSITIVE_PORTS.has(port) ? 'sensitive'
    : SAFE_PORTS.has(port) ? 'safe'
    : 'default'

  const PORT_LABELS: Record<number, string> = {
    21: 'FTP', 22: 'SSH', 23: 'Telnet', 25: 'SMTP', 53: 'DNS',
    80: 'HTTP', 110: 'POP3', 139: 'NetBIOS', 443: 'HTTPS', 445: 'SMB',
    1900: 'UPnP', 3306: 'MySQL', 3389: 'RDP', 5432: 'PgSQL',
    8000: 'HTTP', 8080: 'HTTP', 8443: 'HTTPS', 9100: 'Print',
  }

  return (
    <span className={`inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-xs font-mono border font-medium ${VARIANTS[variant]}`}>
      {port}
      {PORT_LABELS[port] && <span className="opacity-70">·{PORT_LABELS[port]}</span>}
    </span>
  )
}

export default function Badge({ children, variant = 'default', size = 'sm' }: BadgeProps) {
  return (
    <span
      className={`
        inline-flex items-center rounded border font-medium
        ${size === 'xs' ? 'px-1.5 py-0.5 text-xs' : 'px-2 py-1 text-xs'}
        ${VARIANTS[variant]}
      `}
    >
      {children}
    </span>
  )
}
