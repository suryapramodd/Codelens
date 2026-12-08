import { Link } from '../lib/router'

export function LogoMark({ size = 32 }) {
  return <svg className="logo-mark" width={size} height={size} viewBox="0 0 64 64" aria-hidden="true">
    <defs><linearGradient id="lm-g" x1="0" y1="0" x2="64" y2="64" gradientUnits="userSpaceOnUse"><stop offset="0" stopColor="#3b6cf6"/><stop offset="1" stopColor="#5b3df0"/></linearGradient></defs>
    <rect width="64" height="64" rx="15" fill="url(#lm-g)"/>
    <circle cx="28" cy="28" r="14.5" fill="none" stroke="#fff" strokeWidth="6"/>
    <path d="M39 39l13 13" stroke="#fff" strokeWidth="7" strokeLinecap="round"/>
    <path d="M24 23.5l-4.5 4.5 4.5 4.5M32 23.5l4.5 4.5-4.5 4.5" fill="none" stroke="#5eead4" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round"/>
  </svg>
}

export function Brand({ to = '/', size = 32 }) {
  return <Link to={to} className="brand" aria-label="CodeLens home"><LogoMark size={size}/><span className="brand-word">Code<span>Lens</span></span></Link>
}
