const DEFAULTS = { size: 'md', contrast: 'normal', motion: 'full', compact: false }
const KEY = 'codelens-a11y'

export function loadPrefs() {
  try { return { ...DEFAULTS, ...JSON.parse(localStorage.getItem(KEY) || '{}') } } catch { return { ...DEFAULTS } }
}
export function savePrefs(p) { try { localStorage.setItem(KEY, JSON.stringify(p)) } catch { /* ignore */ } }
export function applyPrefs(p) {
  const d = document.documentElement.dataset
  d.size = p.size; d.contrast = p.contrast; d.motion = p.motion; d.density = p.compact ? 'compact' : 'comfortable'
}

export function getTheme() { try { return localStorage.getItem('codelens-theme') || 'system' } catch { return 'system' } }
export function applyTheme(theme) {
  const dark = theme === 'dark' || (theme === 'system' && window.matchMedia('(prefers-color-scheme: dark)').matches)
  document.documentElement.dataset.theme = dark ? 'dark' : 'light'
  try { localStorage.setItem('codelens-theme', theme) } catch { /* ignore */ }
  return dark ? 'dark' : 'light'
}
