
import { useEffect, useRef } from 'react'
import { Loader2, Moon, Sun, X } from 'lucide-react'
import { cls } from '../lib/format'

export const Spinner = ({ size = 16 }) => (
  <Loader2 className="spin" size={size} aria-hidden="true" />
)

export function Badge({ tone = 'neutral', children, dot }) {
  return (
    <span className={cls('badge', `badge-${tone}`)}>
      {dot && <i aria-hidden="true" />}
      {children}
    </span>
  )
}

export function SeverityBadge({ level = 'info' }) {
  return <span className={cls('sev', `sev-${level}`)}>{level}</span>
}

export function EmptyState({ icon: Icon, title, children, action }) {
  return (
    <div className="empty">
      {Icon && <div className="empty-icon"><Icon size={22} /></div>}
      <h3>{title}</h3>
      {children && <p>{children}</p>}
      {action}
    </div>
  )
}

export function PageHeader({ eyebrow, title, description, actions }) {
  return (
    <div className="page-header">
      <div>
        {eyebrow && <div className="eyebrow">{eyebrow}</div>}
        <h1>{title}</h1>
        {description && <p>{description}</p>}
      </div>
      {actions && <div className="page-actions">{actions}</div>}
    </div>
  )
}

export function ThemeToggle({ theme, setTheme }) {
  const dark =
    theme === 'dark' ||
    (theme === 'system' &&
      document.documentElement.dataset.theme === 'dark')

  const toggleTheme = () => {
    const nextTheme = dark ? 'light' : 'dark'
    setTheme(nextTheme)
  }

  return (
    <button
      type="button"
      className="icon-btn"
      onClick={toggleTheme}
      aria-label={dark ? 'Switch to light mode' : 'Switch to dark mode'}
      title={dark ? 'Switch to light mode' : 'Switch to dark mode'}
      data-theme-state={dark ? 'dark' : 'light'}
    >
      {dark ? <Sun size={18} /> : <Moon size={18} />}
    </button>
  )
}

export function Skeleton({ h = 16, w = '100%', r = 8 }) {
  return (
    <span
      className="skeleton"
      style={{ height: h, width: w, borderRadius: r }}
      aria-hidden="true"
    />
  )
}

/* Accessible modal: focus trap, Escape to close, restores focus. */
export function Modal({ title, eyebrow, onClose, children, footer, wide }) {
  const ref = useRef(null)

  useEffect(() => {
    const prev = document.activeElement
    const node = ref.current
    const focusables = () =>
      node.querySelectorAll(
        'button,[href],input,select,textarea,[tabindex]:not([tabindex="-1"])'
      )

    focusables()[0]?.focus()

    const onKey = e => {
      if (e.key === 'Escape') {
        e.stopPropagation()
        onClose()
      }

      if (e.key === 'Tab') {
        const f = [...focusables()].filter(el => !el.disabled)
        if (!f.length) return

        const first = f[0]
        const last = f[f.length - 1]

        if (e.shiftKey && document.activeElement === first) {
          e.preventDefault()
          last.focus()
        } else if (!e.shiftKey && document.activeElement === last) {
          e.preventDefault()
          first.focus()
        }
      }
    }

    document.addEventListener('keydown', onKey)
    document.body.style.overflow = 'hidden'

    return () => {
      document.removeEventListener('keydown', onKey)
      document.body.style.overflow = ''
      prev?.focus?.()
    }
  }, [onClose])

  return (
    <div
      className="modal-backdrop"
      onMouseDown={e => {
        if (e.target === e.currentTarget) onClose()
      }}
    >
      <section
        ref={ref}
        className={cls('modal', wide && 'modal-wide')}
        role="dialog"
        aria-modal="true"
        aria-label={title}
      >
        <header className="modal-head">
          <div>
            {eyebrow && <div className="eyebrow">{eyebrow}</div>}
            <h2>{title}</h2>
          </div>
          <button
            className="icon-btn"
            onClick={onClose}
            aria-label="Close"
          >
            <X size={18} />
          </button>
        </header>

        <div className="modal-body">{children}</div>
        {footer && <footer className="modal-foot">{footer}</footer>}
      </section>
    </div>
  )
}

export function Segmented({ label, value, onChange, options }) {
  return (
    <div className="segmented" role="radiogroup" aria-label={label}>
      {options.map(([v, text, Icon]) => (
        <button
          type="button"
          key={v}
          role="radio"
          aria-checked={value === v}
          className={cls(value === v && 'on')}
          onClick={() => onChange(v)}
        >
          {Icon && <Icon size={15} />}
          {text}
        </button>
      ))}
    </div>
  )
}

export function Switch({ checked, onChange, label }) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      aria-label={label}
      className={cls('switch', checked && 'on')}
      onClick={() => onChange(!checked)}
    >
      <span />
    </button>
  )
}
