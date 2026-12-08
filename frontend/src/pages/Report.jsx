import { AlertCircle, AlertTriangle, ArrowDownToLine, ArrowLeft, Check, CheckCircle2, ChevronDown, Copy, FileCode2, FileJson, FileText, Gauge, ListFilter, Search, Sparkles } from 'lucide-react'
import { useEffect, useMemo, useState } from 'react'
import { Badge, EmptyState, PageHeader, SeverityBadge, Skeleton } from '../components/ui'
import { useToast } from '../components/Toasts'
import { cls, download, plural, prettyDate, SEV_ORDER, SEVERITIES, toCsv } from '../lib/format'
import { Link, usePageTitle } from '../lib/router'
import { useWorkspace } from '../lib/workspace'
import NotFound from './NotFound'

const TABS = [['summary', 'Summary'], ['findings', 'Findings'], ['quality', 'Complexity'], ['tests', 'Tests'], ['recs', 'Recommendations']]

export default function Report({ jobId }) {
  const { getReport, downloadReport, recent } = useWorkspace()
  const [state, setState] = useState({ loading: true, data: null, error: '' })
  const [tab, setTab] = useState('summary')
  usePageTitle(state.data?.project_name || 'Report')

  useEffect(() => {
    let alive = true
    setState({ loading: true, data: null, error: '' }); setTab('summary')
    getReport(jobId).then(data => alive && setState({ loading: false, data, error: '' }))
      .catch(e => alive && setState({ loading: false, data: null, error: e.message, status: e.status }))
    return () => { alive = false }
  }, [jobId, getReport])

  if (state.loading) return <div className="rep-skel"><Skeleton h={32} w={280}/><Skeleton h={92} r={14}/><Skeleton h={320} r={14}/></div>
  if (state.error) return state.status === 404
    ? <NotFound inApp/>
    : <EmptyState icon={AlertCircle} title="Could not load this report" action={<Link className="btn btn-secondary" to="/app/reports"><ArrowLeft size={15}/> Back to reports</Link>}>{state.error}</EmptyState>

  const data = state.data
  const res = data.results || {}
  const analyzer = res.analyzer || {}
  const findings = analyzer.findings || []
  const counts = analyzer.summary || {}
  const tests = data.summary?.tests || {}
  const recs = res.ai_recommendations?.recommendations || []
  const reportId = data.report?.report_id
  const failed = data.status === 'failed'
  const score = data.results?.score ?? data.report?.summary?.score ?? null
  const scoreExplanation = data.results?.score_explanation ?? null

  return <>
    <PageHeader eyebrow={<Link to="/app/reports" className="crumb-back"><ArrowLeft size={13}/> Reports</Link>} title={data.project_name || 'Analysis report'}
      description={<>Job <code>{data.job_id}</code>{data.status && <> · <Badge tone={failed ? 'danger' : 'success'} dot>{data.status}</Badge></>}</>}
      actions={<><button className="btn btn-secondary btn-sm" disabled={!reportId} onClick={() => downloadReport('json', reportId, data.project_name)}><FileJson size={15}/> JSON</button><button className="btn btn-primary btn-sm" disabled={!reportId} onClick={() => downloadReport('pdf', reportId, data.project_name)}><ArrowDownToLine size={15}/> Download PDF</button></>}/>

    <div className="tabs" role="tablist" aria-label="Report sections">
      {TABS.map(([id, label]) => <button key={id} role="tab" id={`tab-${id}`} aria-selected={tab === id} aria-controls={`panel-${id}`} className={cls(tab === id && 'on')} onClick={() => setTab(id)}>
        {label}{id === 'findings' && findings.length > 0 && <em>{findings.length}</em>}{id === 'recs' && recs.length > 0 && <em>{recs.length}</em>}</button>)}
    </div>
    <div role="tabpanel" id={`panel-${tab}`} aria-labelledby={`tab-${tab}`}>
      {tab === 'summary' && <Summary data={{ ...data, created_at: data.created_at || recent.find(r => r.job_id === data.job_id)?.created_at }} counts={counts} tests={tests} findings={findings} recs={recs} analyzer={analyzer} goto={setTab} failed={failed} score={score} scoreExplanation={scoreExplanation}/>}
      {tab === 'findings' && <Findings findings={findings} jobId={data.job_id}/>}
      {tab === 'quality' && <Quality metrics={analyzer.metrics}/>}
      {tab === 'tests' && <Tests tests={tests} runner={res.test_runner}/>}
      {tab === 'recs' && <Recs recs={recs}/>}
    </div>
  </>
}

function Summary({ data, counts, tests, findings, recs, analyzer, goto, failed, score, scoreExplanation }) {
  const sev = SEVERITIES.map(k => [k, counts[k] ?? findings.filter(f => f.severity === k).length])
  const total = counts.total_findings ?? findings.length
  const top = [...findings].sort((a, b) => (SEV_ORDER[a.severity] ?? 9) - (SEV_ORDER[b.severity] ?? 9)).slice(0, 4)
  const toolEntries = Object.entries(analyzer.tools || {})
  return <>
    {failed && <div className="callout callout-error" role="alert"><AlertCircle size={17}/><span>This analysis did not finish. {data.error || ''}</span></div>}
    {score != null && <ScoreCard score={score} explanation={scoreExplanation}/>}
    <div className="stat-grid">
      <Metric icon={FileCode2} label="Python files" value={data.summary?.python_files ?? '—'}/>
      <Metric icon={AlertTriangle} label="Findings" value={total} tone="warn"/>
      <Metric icon={CheckCircle2} label="Tests passed" value={tests.passed ?? 0} tone="ok"/>
      <Metric icon={AlertCircle} label="Tests failed" value={tests.failed ?? 0} tone={tests.failed ? 'danger' : 'brand'}/>
    </div>
    <div className="two-col">
      <section className="card"><div className="card-head"><div><h2>Findings by severity</h2><p>{plural(total, 'finding')} from static analysis</p></div></div>
        {total === 0 ? <EmptyState icon={CheckCircle2} title="No findings">The analyzers did not report any issues.</EmptyState> : <>
          <div className="sevbar" role="img" aria-label={sev.map(([k, n]) => `${n} ${k}`).join(', ')}>{sev.filter(([, n]) => n).map(([k, n]) => <span key={k} className={`s-${k}`} style={{ flex: n }}/>)}</div>
          <ul className="sev-legend">{sev.map(([k, n]) => <li key={k}><i className={`s-${k}`}/><span>{k}</span><strong>{n}</strong></li>)}</ul>
          {top.length > 0 && <><h3 className="mini-h">Most severe</h3><ul className="top-list">{top.map((f, i) => <li key={i}><SeverityBadge level={f.severity}/><span><strong>{f.message}</strong><code>{f.file}{f.line ? `:${f.line}` : ''}</code></span></li>)}</ul><button className="link-btn" onClick={() => goto('findings')}>See all findings →</button></>}</>}
      </section>
      <section className="card"><div className="card-head"><div><h2>Analysis details</h2><p>Tools that ran</p></div></div>
        <dl className="kv"><dt>Created</dt><dd>{prettyDate(data.created_at)}</dd><dt>Recommendations</dt><dd>{recs.length}</dd><dt>Code executed</dt><dd>{analyzer.code_execution ? 'Yes' : 'No (static analysis)'}</dd></dl>
        {toolEntries.length > 0 && <div className="chips">{toolEntries.map(([k, v]) => { const s = typeof v === 'string' ? v : v?.status || 'ok'; return <Badge key={k} tone={/error|fail/i.test(s) ? 'danger' : 'success'} dot>{k.replace(/_/g, ' ')}</Badge> })}</div>}
        {(analyzer.notes || []).length > 0 && <ul className="notes">{analyzer.notes.map(n => <li key={n}>{n}</li>)}</ul>}
      </section>
    </div>
    {recs.length > 0 && <section className="card"><div className="card-head"><div><h2>Top recommendations</h2><p>What to do first</p></div><button className="btn btn-ghost btn-sm" onClick={() => goto('recs')}>View all</button></div><RecList recs={recs.slice(0, 3)}/></section>}
  </>
}

function ScoreCard({ score, explanation }) {
  const tone = score >= 80 ? 'good' : score >= 60 ? 'mid' : 'low'
  const label = score >= 80 ? 'Healthy' : score >= 60 ? 'Needs attention' : 'At risk'
  const deductions = explanation?.deductions || {}
  return <section className={`score-card score-${tone}`} aria-label={`Project health score ${score} out of 100`}>
    <div className="score-main">
      <span className="score-kicker"><Gauge size={16}/> CodeLens Project Health Score</span>
      <strong className="score-number">{score}<small>/100</small></strong>
      <Badge tone={score >= 80 ? 'success' : score >= 60 ? 'warn' : 'danger'}>{label}</Badge>
    </div>
    <div className="score-detail">
      <p>A weighted estimate based on static-analysis findings, available test results, maintainability and complexity.</p>
      <div className="score-breakdown">
        {Object.entries({ 'Static analysis': deductions.static_analysis, 'Tests': deductions.tests, 'Maintainability': deductions.maintainability, 'Complexity': deductions.complexity }).map(([name, value]) =>
          <span key={name}><small>{name}</small><b>{value == null ? '—' : `−${value}`}</b></span>
        )}
      </div>
      {explanation?.tests_available === false && <small className="score-note">No test results were available; the test component was not deducted.</small>}
    </div>
  </section>
}

function Metric({ icon: Icon, label, value, tone = 'brand' }) {
  return <div className="stat"><span className={cls('stat-ic', `tone-${tone}`)}><Icon size={18}/></span><div><span className="stat-label">{label}</span><strong>{value}</strong></div></div>
}

const PAGE = 20
function Findings({ findings, jobId }) {
  const toast = useToast()
  const [q, setQ] = useState('')
  const [sev, setSev] = useState('all')
  const [tool, setTool] = useState('all')
  const [sort, setSort] = useState('severity')
  const [limit, setLimit] = useState(PAGE)
  const [open, setOpen] = useState(null)
  const tools = useMemo(() => [...new Set(findings.map(f => f.tool).filter(Boolean))].sort(), [findings])
  const rows = useMemo(() => {
    const s = q.trim().toLowerCase()
    const out = findings.filter(f => (sev === 'all' || f.severity === sev) && (tool === 'all' || f.tool === tool) &&
      (!s || `${f.message} ${f.file} ${f.rule_id} ${f.tool}`.toLowerCase().includes(s)))
    const by = { severity: (a, b) => (SEV_ORDER[a.severity] ?? 9) - (SEV_ORDER[b.severity] ?? 9), file: (a, b) => (a.file || '').localeCompare(b.file || '') || (a.line || 0) - (b.line || 0), rule: (a, b) => (a.rule_id || '').localeCompare(b.rule_id || '') }
    return [...out].sort(by[sort])
  }, [findings, q, sev, tool, sort])
  useEffect(() => setLimit(PAGE), [q, sev, tool, sort])

  const exportAs = fmt => {
    const cols = ['severity', 'tool', 'rule_id', 'file', 'line', 'column', 'category', 'message']
    if (fmt === 'csv') download(`codelens-findings-${jobId}.csv`, new Blob([toCsv(rows, cols)], { type: 'text/csv' }))
    else download(`codelens-findings-${jobId}.json`, new Blob([JSON.stringify(rows, null, 2)], { type: 'application/json' }))
    toast.success(`Exported ${plural(rows.length, 'finding')}.`)
  }
  const copy = async f => { try { await navigator.clipboard.writeText(`${f.file}${f.line ? `:${f.line}` : ''}`); toast.success('Location copied.') } catch { toast.error('Could not copy.') } }

  if (!findings.length) return <section className="card"><EmptyState icon={CheckCircle2} title="No findings">Nothing to review. Nice work.</EmptyState></section>
  return <section className="card">
    <div className="filters">
      <label className="search"><Search size={16}/><input value={q} onChange={e => setQ(e.target.value)} placeholder="Search message, file or rule" aria-label="Search findings"/></label>
      <label className="select"><ListFilter size={15}/><select value={sev} onChange={e => setSev(e.target.value)} aria-label="Severity"><option value="all">All severities</option>{SEVERITIES.map(s => <option key={s} value={s}>{s[0].toUpperCase() + s.slice(1)}</option>)}</select></label>
      <label className="select"><Gauge size={15}/><select value={tool} onChange={e => setTool(e.target.value)} aria-label="Tool"><option value="all">All tools</option>{tools.map(t => <option key={t} value={t}>{t}</option>)}</select></label>
      <label className="select"><span className="dim">Sort</span><select value={sort} onChange={e => setSort(e.target.value)} aria-label="Sort by"><option value="severity">Severity</option><option value="file">File</option><option value="rule">Rule</option></select></label>
      <div className="export"><button className="btn btn-ghost btn-sm" onClick={() => exportAs('csv')} disabled={!rows.length}><ArrowDownToLine size={14}/> CSV</button><button className="btn btn-ghost btn-sm" onClick={() => exportAs('json')} disabled={!rows.length}>JSON</button></div>
    </div>
    <p className="result-count" aria-live="polite">Showing {Math.min(limit, rows.length)} of {plural(rows.length, 'finding')}</p>
    <ul className="finds">{rows.slice(0, limit).map((f, i) => {
      const isOpen = open === i
      return <li key={`${f.tool}-${f.file}-${f.line}-${f.rule_id}-${i}`} className={cls(isOpen && 'open')}>
        <button className="find-head" aria-expanded={isOpen} onClick={() => setOpen(isOpen ? null : i)}>
          <SeverityBadge level={f.severity}/><span className="find-main"><strong>{f.message || f.rule_id}</strong><span><code>{f.file}{f.line ? `:${f.line}` : ''}</code><em>{f.tool}{f.rule_id ? ` · ${f.rule_id}` : ''}</em></span></span><ChevronDown size={17} className="chev"/></button>
        {isOpen && <div className="find-body"><dl className="kv"><dt>File</dt><dd><code>{f.file}</code></dd><dt>Position</dt><dd>{f.line ? `Line ${f.line}${f.column != null ? `, column ${f.column}` : ''}` : '—'}</dd><dt>Tool</dt><dd>{f.tool}</dd><dt>Rule</dt><dd><code>{f.rule_id}</code></dd><dt>Category</dt><dd>{(f.category || '').replace(/_/g, ' ') || '—'}</dd>{f.confidence && <><dt>Confidence</dt><dd>{f.confidence}</dd></>}</dl>
          <button className="btn btn-secondary btn-sm" onClick={() => copy(f)}><Copy size={14}/> Copy location</button></div>}
      </li>
    })}</ul>
    {rows.length === 0 && <EmptyState icon={Search} title="No findings match">Try a different search or filter.</EmptyState>}
    {rows.length > limit && <button className="btn btn-secondary btn-block" onClick={() => setLimit(l => l + PAGE)}>Show {Math.min(PAGE, rows.length - limit)} more</button>}
  </section>
}

function Quality({ metrics }) {
  const cc = [...(metrics?.complexity || [])].sort((a, b) => (b.complexity || 0) - (a.complexity || 0))
  const mi = [...(metrics?.maintainability || [])].sort((a, b) => (a.maintainability_index ?? 100) - (b.maintainability_index ?? 100))
  if (!cc.length && !mi.length) return <section className="card"><EmptyState icon={Gauge} title="No complexity data">Radon did not return metrics for this project.</EmptyState></section>
  const worst = cc[0]?.complexity || 1
  return <div className="two-col">
    <section className="card"><div className="card-head"><div><h2>Most complex functions</h2><p>Cyclomatic complexity, highest first</p></div></div>
      <ul className="metric-list">{cc.slice(0, 12).map((m, i) => <li key={i}><span className={cls('rank', `rank-${m.rank}`)}>{m.rank}</span><span className="ml-main"><strong>{m.name}</strong><code>{m.file}:{m.line}</code><span className="meter"><span style={{ width: `${Math.max(6, (m.complexity / worst) * 100)}%` }}/></span></span><b>{m.complexity}</b></li>)}</ul></section>
    <section className="card"><div className="card-head"><div><h2>Maintainability index</h2><p>Lowest scoring files first (higher is better)</p></div></div>
      <ul className="metric-list">{mi.slice(0, 12).map((m, i) => <li key={i}><span className={cls('rank', `rank-${m.rank}`)}>{m.rank}</span><span className="ml-main"><strong>{m.file}</strong><span className="meter"><span style={{ width: `${Math.min(100, m.maintainability_index || 0)}%` }}/></span></span><b>{Math.round(m.maintainability_index ?? 0)}</b></li>)}</ul></section>
  </div>
}

function Tests({ tests, runner }) {
  const r = runner?.result || {}
  const cov = r.coverage?.percent
  const hasData = (tests.passed || tests.failed || tests.errors) || r.output
  if (!hasData && cov == null) return <section className="card"><EmptyState icon={FileText} title="No test results">No runnable pytest tests were found in this project.</EmptyState></section>
  return <section className="card">
    <div className="card-head"><div><h2>Test results</h2><p>pytest execution summary</p></div><Badge tone={tests.failed || tests.errors ? 'warn' : 'success'} dot>{tests.failed || tests.errors ? 'Failures found' : 'All passing'}</Badge></div>
    <div className="test-counts"><div><strong className="t-ok">{tests.passed ?? 0}</strong><span>Passed</span></div><div><strong className="t-bad">{tests.failed ?? 0}</strong><span>Failed</span></div><div><strong>{tests.errors ?? 0}</strong><span>Errors</span></div></div>
    {cov != null && <div className="cov"><div><span>Code coverage</span><strong>{cov}%</strong></div><div className="bar"><span style={{ width: `${Math.min(100, cov)}%` }}/></div></div>}
    {r.output && <details className="output"><summary>View test output</summary><pre>{r.output}</pre></details>}
  </section>
}

function RecList({ recs }) {
  return <ul className="recs">{recs.map((r, i) => <li key={i}><span className={cls('prio', r.priority === 'high' && 'high')}>{r.priority === 'high' ? 'High' : 'Normal'}</span><div><strong>{(r.category || 'general').replace(/_/g, ' ')}</strong><p>{r.recommendation || r.finding}</p></div></li>)}</ul>
}
function Recs({ recs }) {
  if (!recs.length) return <section className="card"><EmptyState icon={Sparkles} title="No recommendations">None were returned for this run.</EmptyState></section>
  const sorted = [...recs].sort((a, b) => (a.priority === 'high' ? 0 : 1) - (b.priority === 'high' ? 0 : 1))
  return <section className="card"><div className="card-head"><div><h2>Recommendations</h2><p>{plural(recs.length, 'suggested step')}, most important first</p></div></div><RecList recs={sorted}/></section>
}
