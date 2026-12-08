import { ArrowRight, BarChart3, CheckCircle2, ChevronDown, Code2, FileText, Gauge, Github, Menu, ShieldCheck, Sparkles, UploadCloud, X } from 'lucide-react'
import { useState } from 'react'
import { Brand } from '../components/Brand'
import ProductMock from '../components/ProductMock'
import { ThemeToggle } from '../components/ui'
import { Link, usePageTitle } from '../lib/router'
import { useSession } from '../lib/session'

const FEATURES = [
  { icon: Code2, title: 'Code quality', tool: 'Ruff · Pylint', text: 'Unused imports, risky patterns, naming and maintainability problems, found in seconds.' },
  { icon: ShieldCheck, title: 'Security', tool: 'Bandit', text: 'Insecure Python patterns like eval, weak hashing and hard-coded secrets, ranked by severity.' },
  { icon: Gauge, title: 'Complexity', tool: 'Radon', text: 'See which functions and files are hardest to maintain before they become a problem.' },
  { icon: CheckCircle2, title: 'Tests & coverage', tool: 'pytest · Coverage', text: 'What passed, what failed and how much of your code the tests actually exercise.' },
  { icon: Sparkles, title: 'Prioritized fixes', tool: 'Recommendations', text: 'Findings are turned into a short list of next steps, most important first.' },
  { icon: FileText, title: 'Shareable reports', tool: 'PDF · JSON', text: 'Download a PDF for reviewers or the JSON for your own tooling. Reports stay in your account.' }
]

const FAQ = [
  ['Which languages are supported?', 'CodeLens is built for Python projects today. Only .py files are analyzed; other files in your archive are ignored.'],
  ['What can I upload?', 'A ZIP archive up to 20 MB, or the HTTPS URL of a public GitHub repository. Private repositories are not supported.'],
  ['Does CodeLens run my code?', 'Static analysis (Ruff, Pylint, Bandit, Radon) only reads your files. If your project includes tests, pytest runs them to produce test results, so only submit code you trust and are allowed to share.'],
  ['Who can see my reports?', 'Reports are tied to your account. Download the PDF or JSON to share them with others.'],
  ['Are the findings always correct?', 'Static analysis can produce false positives. Treat findings as a prioritized review list, not a verdict.']
]

export default function Landing() {
  usePageTitle('')
  const { theme, setTheme, status } = useSession()
  const [open, setOpen] = useState(false)
  const signedIn = status === 'signed-in'
  const close = () => setOpen(false)
  return <div className="landing">
    <a className="skip-link" href="#main">Skip to main content</a>
    <header className="l-nav"><div className="l-wrap l-nav-in">
      <Brand/>
      <nav className={open ? 'l-links open' : 'l-links'} aria-label="Primary">
        <a href="#features" onClick={close}>Features</a><a href="#how" onClick={close}>How it works</a><a href="#faq" onClick={close}>FAQ</a>
        <div className="l-links-mobile-actions">{signedIn ? <Link className="btn btn-primary" to="/app">Open workspace</Link> : <><Link className="btn btn-secondary" to="/login">Sign in</Link><Link className="btn btn-primary" to="/signup">Get started free</Link></>}</div>
      </nav>
      <div className="l-actions">
        <ThemeToggle theme={theme} setTheme={setTheme}/>
        {signedIn ? <Link className="btn btn-primary btn-sm" to="/app">Open workspace</Link> : <><Link className="btn btn-ghost btn-sm l-hide-sm" to="/login">Sign in</Link><Link className="btn btn-primary btn-sm l-hide-sm" to="/signup">Get started free</Link></>}
        <button className="icon-btn l-burger" aria-label={open ? 'Close menu' : 'Open menu'} aria-expanded={open} onClick={() => setOpen(!open)}>{open ? <X size={20}/> : <Menu size={20}/>}</button>
      </div>
    </div></header>

    <main id="main" tabIndex="-1">
      <section className="l-hero"><div className="l-wrap l-hero-grid">
        <div className="l-hero-copy">
          <div className="pill"><span className="pill-dot"/> Free for Python projects</div>
          <h1>Know your code.<br/><span className="grad">Ship with confidence.</span></h1>
          <p className="lead">Upload a ZIP or paste a GitHub link. CodeLens checks quality and security, measures complexity, runs your tests and hands you one clear report with prioritized fixes.</p>
          <div className="l-cta-row">
            <Link className="btn btn-primary btn-lg" to={signedIn ? '/app/analyze' : '/signup'}><UploadCloud size={18}/> Analyze my project <ArrowRight size={17}/></Link>
            <a className="btn btn-secondary btn-lg" href="#how">See how it works</a>
          </div>
          <ul className="l-checks"><li><CheckCircle2 size={16}/> ZIP or GitHub URL</li><li><CheckCircle2 size={16}/> PDF &amp; JSON reports</li><li><CheckCircle2 size={16}/> No tools to install</li></ul>
        </div>
        <ProductMock/>
      </div></section>

      <section className="l-tools" aria-label="Analysis tools"><div className="l-wrap"><p>Powered by trusted open-source tools</p>
        <ul><li>Ruff</li><li>Pylint</li><li>Bandit</li><li>Radon</li><li>pytest</li><li>coverage.py</li></ul></div></section>

      <section className="l-section" id="features"><div className="l-wrap">
        <div className="l-head"><div className="eyebrow">What you get</div><h2>Everything a code review needs, in one report</h2><p>Six checks run together so you do not have to configure or stitch any of them yourself.</p></div>
        <div className="feat-grid">{FEATURES.map(({ icon: Icon, title, tool, text }) => <article className="feat" key={title}><div className="feat-icon"><Icon size={20}/></div><div className="feat-tool">{tool}</div><h3>{title}</h3><p>{text}</p></article>)}</div>
      </div></section>

      <section className="l-section l-alt" id="how"><div className="l-wrap">
        <div className="l-head"><div className="eyebrow">How it works</div><h2>From project to report in minutes</h2></div>
        <ol className="steps">
          <li><span className="step-n">1</span><h3>Create a free account</h3><p>Sign up with your email. Your reports stay private to you.</p></li>
          <li><span className="step-n">2</span><h3>Add your project</h3><p>Drop in a ZIP up to 20 MB or paste a public GitHub repository URL.</p></li>
          <li><span className="step-n">3</span><h3>Read, filter, act</h3><p>Search findings by severity and tool, follow recommendations, download the PDF.</p></li>
        </ol>
        <div className="report-peek" aria-hidden="true">
          <div className="rp-head"><strong>requests-main.zip</strong><span className="badge badge-success"><i/>Completed</span></div>
          <div className="rp-metrics"><div><b>84</b><span>Python files</span></div><div><b>37</b><span>Findings</span></div><div><b>212</b><span>Tests passed</span></div><div><b>0</b><span>Tests failed</span></div></div>
          <div className="sevbar"><span style={{ flex: 2 }} className="s-critical"/><span style={{ flex: 5 }} className="s-high"/><span style={{ flex: 11 }} className="s-medium"/><span style={{ flex: 19 }} className="s-low"/></div>
          <div className="rp-legend"><span><i className="s-critical"/>2 critical</span><span><i className="s-high"/>5 high</span><span><i className="s-medium"/>11 medium</span><span><i className="s-low"/>19 low</span></div>
        </div>
      </div></section>

      <section className="l-section" id="faq"><div className="l-wrap l-narrow">
        <div className="l-head"><div className="eyebrow">FAQ</div><h2>Good questions</h2></div>
        <div className="faq">{FAQ.map(([q, a]) => <details key={q}><summary>{q}<ChevronDown size={18}/></summary><p>{a}</p></details>)}</div>
      </div></section>

      <section className="l-cta"><div className="l-wrap l-cta-in">
        <BarChart3 size={30}/><h2>Ready to see what your code is telling you?</h2><p>Create a free account and run your first analysis in a couple of minutes.</p>
        <Link className="btn btn-light btn-lg" to={signedIn ? '/app/analyze' : '/signup'}>{signedIn ? 'Analyze a project' : 'Create free account'} <ArrowRight size={17}/></Link>
      </div></section>
    </main>

    <footer className="l-foot"><div className="l-wrap l-foot-in">
      <div><Brand/><p>Code intelligence for better Python software.</p></div>
      <nav aria-label="Product"><h4>Product</h4><a href="#features">Features</a><a href="#how">How it works</a><a href="#faq">FAQ</a></nav>
      <nav aria-label="Account"><h4>Account</h4><Link to="/login">Sign in</Link><Link to="/signup">Create account</Link></nav>
      <nav aria-label="Legal"><h4>Legal</h4><Link to="/privacy">Privacy</Link><Link to="/terms">Terms</Link></nav>
    </div><div className="l-wrap l-copy"><span>© {new Date().getFullYear()} CodeLens. All rights reserved.</span><span className="l-gh"><Github size={14}/> Findings may include false positives.</span></div></footer>
  </div>
}
