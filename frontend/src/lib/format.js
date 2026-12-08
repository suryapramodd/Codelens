export const cls = (...parts) => parts.filter(Boolean).join(' ')

export const prettyDate = value => {
  if (!value) return '—'
  const d = new Date(value)
  return Number.isNaN(d.getTime()) ? '—' : d.toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' })
}

export function timeAgo(value) {
  if (!value) return ''
  const s = Math.round((Date.now() - new Date(value).getTime()) / 1000)
  if (Number.isNaN(s)) return ''
  if (s < 45) return 'just now'
  if (s < 3600) return `${Math.round(s / 60)} min ago`
  if (s < 86400) return `${Math.round(s / 3600)} h ago`
  if (s < 86400 * 7) return `${Math.round(s / 86400)} d ago`
  return prettyDate(value).split(',')[0]
}

export const formatBytes = n => n < 1024 * 1024 ? `${(n / 1024).toFixed(0)} KB` : `${(n / 1024 / 1024).toFixed(2)} MB`
export const plural = (n, one, many = `${one}s`) => `${n} ${n === 1 ? one : many}`
export const initials = (s = '') => (s.split(/[\s@._-]+/).filter(Boolean).slice(0, 2).map(p => p[0]).join('') || 'U').toUpperCase()

export function isValidGitHubUrl(value) {
  try {
    const url = new URL(value.trim())
    const parts = url.pathname.split('/').filter(Boolean)
    return url.protocol === 'https:' && url.hostname.toLowerCase() === 'github.com' &&
      parts.length >= 2 && !parts.some(part => part === '..')
  } catch { return false }
}

export function download(filename, blob) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url; a.download = filename
  document.body.appendChild(a); a.click(); a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 1500)
}

export const SEVERITIES = ['critical', 'high', 'medium', 'low', 'info']
export const SEV_ORDER = { critical: 0, high: 1, medium: 2, low: 3, info: 4 }

export function toCsv(rows, cols) {
  const esc = v => { const s = v == null ? '' : String(v); return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s }
  return [cols.join(','), ...rows.map(r => cols.map(c => esc(r[c])).join(','))].join('\n')
}
