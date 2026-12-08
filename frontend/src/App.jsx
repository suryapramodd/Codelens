import { Suspense } from 'react'
import { Spinner } from './components/ui'
import { Router, useRouter } from './lib/router'
import { SessionProvider, useSession } from './lib/session'
import { ToastProvider } from './components/Toasts'
import { WorkspaceProvider } from './lib/workspace'
import Analyze from './pages/Analyze'
import Auth from './pages/Auth'
import Dashboard from './pages/Dashboard'
import Health from './pages/Health'
import Landing from './pages/Landing'
import Legal from './pages/Legal'
import NotFound from './pages/NotFound'
import Report from './pages/Report'
import Reports from './pages/Reports'
import Shell from './pages/Shell'

const Splash = () => <div className="splash"><Spinner size={24}/><span>Loading…</span></div>

function Routes() {
  const { path, navigate } = useRouter()
  const { status } = useSession()
  const authed = status === 'signed-in'

  if (status === 'loading') return <Splash/>

  if (path === '/') return <Landing/>
  if (path === '/privacy') return <Legal kind="privacy"/>
  if (path === '/terms') return <Legal kind="terms"/>
  if (path === '/login' || path === '/signup') {
    if (authed) { queueMicrotask(() => navigate('/app', { replace: true })); return <Splash/> }
    return <Auth key={path} initial={path === '/signup' ? 'signup' : 'login'}/>
  }

  if (path === '/app' || path.startsWith('/app/')) {
    if (!authed) { queueMicrotask(() => navigate('/login', { replace: true })); return <Splash/> }
    const parts = path.split('/').filter(Boolean).slice(1)
    let title = 'Dashboard', page
    if (!parts.length) page = <Dashboard/>
    else if (parts[0] === 'analyze' && parts.length === 1) { title = 'New analysis'; page = <Analyze/> }
    else if (parts[0] === 'reports' && parts.length === 1) { title = 'Reports'; page = <Reports/> }
    else if (parts[0] === 'reports' && parts.length === 2) { title = 'Report'; page = <Report jobId={decodeURIComponent(parts[1])}/> }
    else if (parts[0] === 'health' && parts.length === 1) { title = 'System health'; page = <Health/> }
    else { title = 'Not found'; page = <NotFound inApp/> }
    return <WorkspaceProvider><Shell title={title}>{page}</Shell></WorkspaceProvider>
  }
  return <NotFound/>
}

export default function App() {
  return <Router><ToastProvider><SessionProvider><Suspense fallback={<Splash/>}><Routes/></Suspense></SessionProvider></ToastProvider></Router>
}
