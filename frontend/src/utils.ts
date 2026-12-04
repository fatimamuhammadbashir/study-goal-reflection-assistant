import type { Trend } from './types'

export function formatDate(value: string | null | undefined): string {
  if (!value) return 'Not recorded'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return new Intl.DateTimeFormat('en-GB', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  }).format(date)
}

export function formatTimestamp(value: string | null | undefined): string {
  if (!value) return 'Not recorded'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return new Intl.DateTimeFormat('en-GB', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  }).format(date)
}

export function pluralise(
  count: number,
  singular: string,
  plural = `${singular}s`,
): string {
  return `${count} ${count === 1 ? singular : plural}`
}

export function formatNumber(value: number): string {
  return value.toLocaleString('en-GB')
}

export function formatMinutes(value: number): string {
  if (value < 60) return `${value} min`
  const hours = Math.floor(value / 60)
  const minutes = value % 60
  return minutes ? `${hours}h ${minutes}m` : `${hours}h`
}

export function formatConfidence(value: number | null | undefined): string {
  if (value === null || value === undefined) return 'Not recorded'
  return `${value}/5`
}

export function trendLabel(value: Trend): string {
  const labels: Record<Trend, string> = {
    complete: 'Goal complete',
    not_enough_data: 'No check-ins yet',
    single_checkin: 'One check-in',
    ahead: 'Ahead of pace',
    on_track: 'In line with plan',
    slightly_behind: 'Slightly behind',
    behind: 'Behind pace',
  }
  return labels[value]
}

export function trendTone(
  value: Trend,
): 'success' | 'warning' | 'danger' | 'neutral' | 'info' {
  if (value === 'complete' || value === 'ahead' || value === 'on_track') {
    return 'success'
  }
  if (value === 'slightly_behind') return 'warning'
  if (value === 'behind') return 'danger'
  if (value === 'single_checkin') return 'info'
  return 'neutral'
}

export function phaseLabel(value: string): string {
  if (value === 'plan') return 'Planning'
  if (value === 'checkin') return 'Check-in'
  return 'End of week'
}

export function focusConfidenceLabel(value: string): string {
  if (value === 'clear') return 'Clear journal cue'
  if (value === 'tentative') return 'Tentative cue'
  if (value === 'ambiguous') return 'More than one cue'
  return 'No clear cue'
}

export function mondayFor(date: Date = new Date()): string {
  const copy = new Date(date.getFullYear(), date.getMonth(), date.getDate())
  const day = copy.getDay()
  const offset = day === 0 ? -6 : 1 - day
  copy.setDate(copy.getDate() + offset)
  const year = copy.getFullYear()
  const month = String(copy.getMonth() + 1).padStart(2, '0')
  const dayOfMonth = String(copy.getDate()).padStart(2, '0')
  return `${year}-${month}-${dayOfMonth}`
}

export function weekLabel(value: string): string {
  return `Week of ${formatDate(value)}`
}

export function clamp(value: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, value))
}

export function formatPercent(value: number): string {
  return `${Math.round(value)}%`
}
