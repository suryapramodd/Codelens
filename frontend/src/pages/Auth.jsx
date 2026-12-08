import { AlertCircle, AlertTriangle, ArrowLeft, ArrowRight, CheckCircle2, Eye, EyeOff, FileText, Gauge, ShieldCheck } from 'lucide-react'
import { useState } from 'react'
import { Brand } from '../components/Brand'
import { Spinner, ThemeToggle } from '../components/ui'
import * as auth from '../lib/auth'
import { AUTH_MODE } from '../lib/config'
import { Link, useRouter, usePageTitle } from '../lib/router'
import { useSession } from '../lib/session'

const COPY = {
  login: ['Welcome back', 'Sign in to your workspace and pick up where you left off.', 'Sign in'],
  signup: ['Create your account', 'Start analyzing your Python projects in minutes.', 'Create account'],
  confirm: ['Verify your email', 'Enter the 6-digit code we sent to your inbox.', 'Verify email'],
  forgot: ['Reset your password', 'We will email you a verification code.', 'Send code'],
  reset: ['Choose a new password', 'Enter the code from your email and a new password.', 'Update password']
}

export default function Auth({ initial = 'login' }) {
  const { signIn, theme, setTheme } = useSession()
  const { navigate } = useRouter()
  const [mode, setMode] = useState(initial)
  const [f, setF] = useState({ name: '', email: '', password: '', code: '', newPassword: '' })
  const [show, setShow] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [title, sub, cta] = COPY[mode]
  usePageTitle(mode === 'signup' ? 'Create account' : 'Sign in')
  const set = k => e => setF({ ...f, [k]: e.target.value })
  const go = m => { setMode(m); setError(''); setMessage(''); if (m === 'login' || m === 'signup') navigate(m === 'login' ? '/login' : '/signup', { replace: true }) }

  async function submit(e) {
    e.preventDefault(); setBusy(true); setError(''); setMessage('')
    try {
      if (mode === 'login') { await signIn(f); navigate('/app', { replace: true }); return }
      if (mode === 'signup') {
        const r = await auth.signUpUser(f); setMode(r.next); setMessage(r.message); setF({ ...f, password: '' })
        if (r.next === 'login') navigate('/login', { replace: true })
      } else if (mode === 'confirm') { await auth.confirmUser(f); setMode('login'); setMessage('Email verified. You can now sign in.') }
      else if (mode === 'forgot') { await auth.startReset(f); setMode('reset'); setMessage('Code sent. Check your email.') }
      else if (mode === 'reset') { await auth.finishReset(f); setMode('login'); setMessage('Password updated. Sign in with your new password.') }
    } catch (err) { setError(err.message || 'Something went wrong. Please try again.') } finally { setBusy(false) }
  }

  const resend = async () => { try { await auth.resendCode(f); setMessage('A new code is on its way.') } catch (e) { setError(e.message) } }
  const needEmail = mode !== 'reset' && mode !== 'confirm'
  const configured = auth.authReady

  return <div className="auth">
    <aside className="auth-side">
      <Brand/>
      <div className="auth-side-copy">
        <h1>Understand your code.<br/>Build with confidence.</h1>
        <p>One workspace for quality checks, security insights, test results and actionable recommendations.</p>
        <ul>
          <li><ShieldCheck size={18}/><span><strong>Security-aware reviews</strong>Surface risky patterns before they ship.</span></li>
          <li><Gauge size={18}/><span><strong>See complexity at a glance</strong>Find the functions that are hardest to maintain.</span></li>
          <li><FileText size={18}/><span><strong>Reports you can share</strong>Download polished PDF or JSON in one click.</span></li>
        </ul>
      </div>
      <small>© {new Date().getFullYear()} CodeLens</small>
    </aside>

    <main id="main" className="auth-main">
      <div className="auth-top"><Link className="btn btn-ghost btn-sm" to="/"><ArrowLeft size={15}/> Home</Link><ThemeToggle theme={theme} setTheme={setTheme}/></div>
      <div className="auth-card">
        <div className="auth-mobile-brand"><Brand/></div>
        <h2>{title}</h2><p className="dim">{sub}</p>
        {!configured ? <div className="callout callout-warn" role="status"><AlertTriangle size={18}/><div><strong>Sign-in is not configured</strong><p>Set <code>VITE_COGNITO_USER_POOL_ID</code> and <code>VITE_COGNITO_USER_POOL_CLIENT_ID</code>, then rebuild the frontend.</p></div></div> :
        <form onSubmit={submit} noValidate={false}>
          {mode === 'signup' && <div className="field"><label htmlFor="name">Full name</label><input id="name" autoComplete="name" value={f.name} onChange={set('name')} placeholder="Ada Lovelace" required minLength={2}/></div>}
          {needEmail && <div className="field"><label htmlFor="email">Email address</label><input id="email" type="email" autoComplete="email" value={f.email} onChange={set('email')} placeholder="you@example.com" required/></div>}
          {(mode === 'login' || mode === 'signup') && <div className="field"><div className="field-row"><label htmlFor="password">Password</label>{mode === 'login' && AUTH_MODE !== 'demo' && <button type="button" className="link-btn" onClick={() => go('forgot')}>Forgot password?</button>}</div>
            <div className="input-wrap"><input id="password" type={show ? 'text' : 'password'} autoComplete={mode === 'login' ? 'current-password' : 'new-password'} value={f.password} onChange={set('password')} placeholder={mode === 'login' ? 'Your password' : 'At least 8 characters'} required minLength={8}/><button type="button" className="input-btn" onClick={() => setShow(!show)} aria-label={show ? 'Hide password' : 'Show password'}>{show ? <EyeOff size={17}/> : <Eye size={17}/>}</button></div></div>}
          {(mode === 'confirm' || mode === 'reset') && <div className="field"><label htmlFor="code">Verification code</label><input id="code" inputMode="numeric" autoComplete="one-time-code" value={f.code} onChange={set('code')} placeholder="123456" required/></div>}
          {mode === 'reset' && <div className="field"><label htmlFor="np">New password</label><input id="np" type="password" autoComplete="new-password" value={f.newPassword} onChange={set('newPassword')} placeholder="At least 8 characters" required minLength={8}/></div>}
          {error && <div className="callout callout-error" role="alert"><AlertCircle size={17}/><span>{error}</span></div>}
          {message && <div className="callout callout-ok" role="status"><CheckCircle2 size={17}/><span>{message}</span></div>}
          <button className="btn btn-primary btn-lg btn-block" disabled={busy}>{busy ? <Spinner/> : null}{cta}{!busy && <ArrowRight size={17}/>}</button>
          {mode === 'confirm' && <button type="button" className="link-btn center" onClick={resend}>Resend code</button>}
          {AUTH_MODE === 'demo' && (mode === 'login' || mode === 'signup') && <p className="demo-note"><AlertTriangle size={14}/> Demo mode: accounts live only in this browser.</p>}
        </form>}
        {configured && <p className="auth-switch">{mode === 'login' ? <>New to CodeLens? <button className="link-btn" onClick={() => go('signup')}>Create an account</button></> : <>Already have an account? <button className="link-btn" onClick={() => go('login')}>Sign in</button></>}</p>}
        <p className="auth-legal">By continuing you agree to the <Link to="/terms">Terms</Link> and <Link to="/privacy">Privacy Policy</Link>.</p>
      </div>
    </main>
  </div>
}
