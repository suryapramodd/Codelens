import { AlertCircle, AlertTriangle, ArrowRight, Check, FileArchive, FileText, FolderGit2, Github, HardDrive, ShieldCheck, Sparkles, UploadCloud, X, Zap, CheckCircle2 } from 'lucide-react'
import { useRef, useState } from 'react'
import { PageHeader, Segmented, Spinner } from '../components/ui'
import { MAX_BYTES } from '../lib/config'
import { cls, formatBytes, isValidGitHubUrl } from '../lib/format'
import { useRouter, usePageTitle } from '../lib/router'
import { useToast } from '../components/Toasts'
import { useWorkspace } from '../lib/workspace'

const STEPS = [
  [FolderGit2, 'Understanding structure', 'Files, imports and dependencies'],
  [ShieldCheck, 'Quality & security analysis', 'Ruff, Pylint, Bandit and Radon'],
  [CheckCircle2, 'Running tests', 'pytest results and coverage'],
  [Sparkles, 'Generating recommendations', 'Prioritized, actionable guidance'],
  [FileText, 'Building your report', 'PDF and JSON files']
]

export default function Analyze() {
  usePageTitle('New analysis')
  const { navigate } = useRouter()
  const toast = useToast()
  const { analysis, runAnalysis, cancelAnalysis } = useWorkspace()
  const [mode, setMode] = useState(() => new URLSearchParams(window.location.search).get('source') === 'github' ? 'github' : 'zip')
  const [file, setFile] = useState(null)
  const [url, setUrl] = useState('')
  const [touched, setTouched] = useState(false)
  const [drag, setDrag] = useState(false)
  const [error, setError] = useState('')
  const input = useRef(null)
  const urlOk = isValidGitHubUrl(url)
  const ready = mode === 'zip' ? !!file : urlOk

  function pick(f) {
    if (!f) return
    if (!f.name.toLowerCase().endsWith('.zip')) return setError('Please choose a .zip archive.')
    if (f.size > MAX_BYTES) return setError(`That file is ${formatBytes(f.size)}. The limit is 20 MB.`)
    if (f.size === 0) return setError('That file is empty.')
    setFile(f); setError('')
  }

  async function submit(e) {
    e.preventDefault()
    if (analysis.busy) return
    if (!ready) { setTouched(true); return }
    setError('')
    try {
      const data = await runAnalysis({ mode, file, url })
      toast.success('Analysis complete.')
      navigate(`/app/reports/${data.job_id}`)
    } catch (err) {
      if (err.name === 'AbortError') toast.info('Analysis cancelled.')
      else setError(err.message || 'Something went wrong. Please try again.')
    }
  }

  if (analysis.busy) return <>
    <PageHeader eyebrow="New analysis" title="Analyzing your project" description="Keep this tab open. Larger projects can take a few minutes."/>
    <section className="card progress-card" aria-live="polite">
      <div className="progress-top"><span className="file-ic"><FileArchive size={18}/></span><div><strong>{analysis.label}</strong><small>Running the analysis pipeline</small></div><button className="btn btn-secondary btn-sm" onClick={cancelAnalysis}><X size={15}/> Cancel</button></div>
      <div className="bar"><span style={{ width: `${((analysis.stage + 0.5) / STEPS.length) * 100}%` }}/></div>
      <ol className="pipe">{STEPS.map(([Icon, t, d], i) => {
        const s = i < analysis.stage ? 'done' : i === analysis.stage ? 'active' : ''
        return <li key={t} className={s}><span className="pipe-ic">{s === 'done' ? <Check size={16}/> : s === 'active' ? <Spinner size={16}/> : <Icon size={16}/>}</span><span><strong>{t}</strong><small>{d}</small></span></li>
      })}</ol>
    </section>
  </>

  return <>
    <PageHeader eyebrow="New analysis" title="Analyze a project" description="Provide a Python project as a ZIP archive or a public GitHub repository."/>
    <div className="analyze-grid">
      <form className="card" onSubmit={submit} noValidate>
        <div className="card-head"><div><h2>Project source</h2><p>Choose how to provide your code.</p></div></div>
        <Segmented label="Project source" value={mode} onChange={m => { setMode(m); setError(''); setTouched(false) }} options={[['zip', 'Upload ZIP', HardDrive], ['github', 'GitHub repository', Github]]}/>

        {mode === 'zip' ? <div className={cls('drop', drag && 'drag', file && 'filled')} role="button" tabIndex={0} aria-label="Upload a project ZIP file"
          onClick={() => !file && input.current?.click()} onKeyDown={e => { if ((e.key === 'Enter' || e.key === ' ') && !file) { e.preventDefault(); input.current?.click() } }}
          onDragOver={e => { e.preventDefault(); setDrag(true) }} onDragLeave={() => setDrag(false)} onDrop={e => { e.preventDefault(); setDrag(false); pick(e.dataTransfer.files?.[0]) }}>
          <input ref={input} type="file" accept=".zip,application/zip,application/x-zip-compressed" hidden onChange={e => { pick(e.target.files?.[0]); e.target.value = '' }}/>
          {file ? <><span className="drop-ic ok"><FileArchive size={26}/></span><strong>{file.name}</strong><span className="dim">{formatBytes(file.size)} · ready to analyze</span><button type="button" className="link-btn" onClick={e => { e.stopPropagation(); setFile(null) }}>Remove file</button></>
            : <><span className="drop-ic"><UploadCloud size={26}/></span><strong>Drop your project ZIP here</strong><span className="dim">or <span className="link-text">browse files</span> · up to 20 MB</span></>}
        </div> : <div className="field gh">
          <label htmlFor="gh">Public repository URL</label>
          <div className="input-wrap"><Github size={17} className="input-ic"/><input id="gh" type="url" inputMode="url" autoComplete="url" spellCheck={false} placeholder="https://github.com/owner/repository" value={url} onChange={e => setUrl(e.target.value)} onBlur={() => setTouched(true)} aria-invalid={touched && !urlOk} aria-describedby="gh-help" className="has-ic"/></div>
          <p id="gh-help" className={cls('help', touched && !urlOk && 'bad')}>{touched && !urlOk ? 'Enter a valid HTTPS GitHub URL like https://github.com/owner/repository.' : 'Private repositories are not supported. Never include access tokens in the URL.'}</p>
        </div>}

        {error && <div className="callout callout-error" role="alert"><AlertCircle size={17}/><span>{error}</span></div>}
        <div className="form-foot"><button className="btn btn-primary btn-lg" disabled={!ready}><Zap size={17}/> Start analysis <ArrowRight size={17}/></button><span className="note"><ShieldCheck size={15}/> Only upload code you are allowed to share.</span></div>
      </form>

      <aside className="card side-card">
        <div className="card-head"><div><h2>What happens next</h2><p>Five automated steps</p></div></div>
        <ol className="pipe static">{STEPS.map(([Icon, t, d]) => <li key={t}><span className="pipe-ic"><Icon size={16}/></span><span><strong>{t}</strong><small>{d}</small></span></li>)}</ol>
        <div className="callout callout-warn"><AlertTriangle size={17}/><span>If your project has tests, they are executed. Only analyze trusted code.</span></div>
      </aside>
    </div>
  </>
}
