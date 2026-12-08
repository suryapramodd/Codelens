import { Activity, FileText, LayoutDashboard, LogOut, Menu, Settings as Cog, X, Zap } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Brand } from '../components/Brand'
import { ThemeToggle } from '../components/ui'
import { cls, initials } from '../lib/format'
import { Link, useRouter } from '../lib/router'
import { useSession } from '../lib/session'
import { useWorkspace } from '../lib/workspace'
import SettingsDialog from './Settings'

const NAV = [
  { to: '/app', label: 'Dashboard', icon: LayoutDashboard, exact: true },
  { to: '/app/analyze', label: 'New analysis', icon: Zap },
  { to: '/app/reports', label: 'Reports', icon: FileText },
  { to: '/app/health', label: 'System health', icon: Activity }
]

export default function Shell({ children, title }) {
  const { path } = useRouter()
  const { user, signOut, theme, setTheme } = useSession()
  const { gateway, recent, analysis } = useWorkspace()
  const [menu, setMenu] = useState(false)
  const [settings, setSettings] = useState(false)
  useEffect(() => setMenu(false), [path])
  useEffect(() => { document.getElementById('app-main')?.focus({ preventScroll: true }) }, [path])
  const name = user?.name || user?.email || user?.username || 'Account'
  const state = gateway === true ? 'online' : gateway === false ? 'offline' : 'checking'
  const active = item => item.exact ? path === item.to : path === item.to || path.startsWith(item.to + '/')

  return <div className="shell">
    <a className="skip-link" href="#app-main">Skip to main content</a>
    <aside className={cls('side', menu && 'open')} aria-label="Main navigation">
      <div className="side-top"><Brand to="/app"/><button className="icon-btn side-x" onClick={() => setMenu(false)} aria-label="Close menu"><X size={18}/></button></div>
      <nav className="side-nav">
        <div className="side-cap">Workspace</div>
        {NAV.map(item => <Link key={item.to} to={item.to} className={cls('side-link', active(item) && 'on')} aria-current={active(item) ? 'page' : undefined}>
          <item.icon size={18}/><span>{item.label}</span>
          {item.to === '/app/reports' && recent.length > 0 && <em>{recent.length}</em>}
          {item.to === '/app/analyze' && analysis.busy && <i className="live-dot" title="Analysis running"/>}
        </Link>)}
      </nav>
      <div className="side-bottom">
        <button className="side-link" onClick={() => setSettings(true)}><Cog size={18}/><span>Settings</span></button>
        <div className="me"><div className="avatar" aria-hidden="true">{initials(name)}</div><div className="me-copy"><strong>{name}</strong><span><i className={cls('dot', state)}/> {gateway === true ? 'Services online' : gateway === false ? 'Services offline' : 'Connecting'}</span></div>
          <button className="icon-btn" onClick={signOut} aria-label="Sign out" title="Sign out"><LogOut size={17}/></button></div>
      </div>
    </aside>
    {menu && <button className="scrim" aria-label="Close menu" onClick={() => setMenu(false)}/>}

    <div className="shell-main">
      <header className="top">
        <button className="icon-btn burger" aria-label="Open menu" onClick={() => setMenu(true)}><Menu size={20}/></button>
        <div className="crumbs"><span>Workspace</span><span aria-hidden="true">/</span><strong>{title}</strong></div>
        <div className="top-actions">
          <span className={cls('conn', state)}><i className={cls('dot', state)}/>{gateway === true ? 'Connected' : gateway === false ? 'Offline' : 'Connecting'}</span>
          <ThemeToggle theme={theme} setTheme={setTheme}/>
          <button className="icon-btn" aria-label="Open settings" onClick={() => setSettings(true)}><Cog size={18}/></button>
          <Link className="btn btn-primary btn-sm" to="/app/analyze"><Zap size={15}/> <span className="hide-sm">New analysis</span></Link>
        </div>
      </header>
      <main id="app-main" className="content" tabIndex="-1">{children}</main>
    </div>
    {settings && <SettingsDialog onClose={() => setSettings(false)}/>}
  </div>
}
