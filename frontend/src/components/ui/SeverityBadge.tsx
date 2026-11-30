import { AlertCircle, AlertTriangle, Info, type LucideIcon } from 'lucide-react'
import type { AlertSeverity } from '../../types'

const STYLES: Record<AlertSeverity, {
  container: string
  icon: LucideIcon
  iconClass: string
  label: string
}> = {
  CRITICAL: {
    container: 'bg-red-500/10 text-red-400 border-red-500/30',
    icon:      AlertCircle,
    iconClass: 'text-red-400',
    label:     'CRITIQUE',
  },
  WARNING: {
    container: 'bg-amber-500/10 text-amber-400 border-amber-500/30',
    icon:      AlertTriangle,
    iconClass: 'text-amber-400',
    label:     'AVERTISSEMENT',
  },
  INFO: {
    container: 'bg-blue-500/10 text-blue-400 border-blue-500/30',
    icon:      Info,
    iconClass: 'text-blue-400',
    label:     'INFO',
  },
}

interface SeverityBadgeProps {
  severity: AlertSeverity
  showLabel?: boolean
  size?: 'sm' | 'md'
}

export default function SeverityBadge({ severity, showLabel = true, size = 'sm' }: SeverityBadgeProps) {
  const { container, icon: Icon, iconClass, label } = STYLES[severity]

  return (
    <span
      className={`
        inline-flex items-center gap-1 border rounded font-semibold tracking-wide
        ${size === 'sm' ? 'px-1.5 py-0.5 text-xs' : 'px-2 py-1 text-xs'}
        ${container}
      `}
    >
      <Icon size={10} className={iconClass} />
      {showLabel && label}
    </span>
  )
}
