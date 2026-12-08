import { AlertTriangle, ArrowRight, CheckCircle2, FileArchive, FileText, FolderGit2, Github, UploadCloud, Zap } from 'lucide-react'
import { Badge, EmptyState, PageHeader, Skeleton } from '../components/ui'
import { cls, plural, timeAgo } from '../lib/format'
import { Link, usePageTitle } from '../lib/router'
import { useSession } from '../lib/session'
import { useWorkspace } from '../lib/workspace'

export default function Dashboard() {
  usePageTitle('Dashboard')
  const { user } = useSession()
  const { recent, reportsLoading, reportsError, gateway, services, loadReports } = useWorkspace()
  const first = (user?.name || user?.email || '').split(/[\s@]/)[0]
  const completed = recent.filter(r => r.status === 'completed')
  const totalFindings = completed.reduce((s, r) => s + (r.findings || 0), 0)
  const totalFailed = completed.reduce((s, r) => s + (r.failed || 0), 0)
  const up = Object.values(services).filter(s => s?.reachable).length
  const hour = new Date().getHours()
  const greet = hour < 12 ? 'Good morning' : hour < 18 ? 'Good afternoon' : 'Good evening'

  return <>
    <PageHeader eyebrow="Dashboard" title={`${greet}${first ? `, ${first}` : ''}`} description="Analyze a Python project and review everything in one place."/>

    <section className="launch">
      <div className="launch-copy"><h2>Analyze a new project</h2><p>Upload a ZIP or paste a public GitHub repository. You will get findings, complexity, test results and recommendations.</p></div>
      <div className="launch-actions">
        <Link className="launch-card" to="/app/analyze"><span className="launch-ic"><UploadCloud size={22}/></span><strong>Upload a ZIP</strong><small>Up to 20 MB</small></Link>
        <Link className="launch-card" to="/app/analyze?source=github"><span className="launch-ic"><Github size={22}/></span><strong>GitHub repository</strong><small>Public repos</small></Link>
      </div>
    </section>

    <div className="stat-grid">
      <Stat label="Analyses run" value={reportsLoading ? null : completed.length} icon={FileText}/>
      <Stat label="Findings across reports" value={reportsLoading ? null : totalFindings} icon={AlertTriangle} tone="warn"/>
      <Stat label="Failed tests" value={reportsLoading ? null : totalFailed} icon={CheckCircle2} tone={totalFailed ? 'danger' : 'ok'}/>
      <Stat label="Services online" value={gateway === null ? null : `${up}/${Object.keys(services).length || '—'}`} icon={Zap} tone={gateway ? 'ok' : 'danger'}/>
    </div>

    <section className="card">
      <div className="card-head"><div><h2>Recent reports</h2><p>Your latest analyses</p></div><Link className="btn btn-ghost btn-sm" to="/app/reports">View all <ArrowRight size={14}/></Link></div>
      {reportsLoading ? <div className="list-skel"><Skeleton h={54}/><Skeleton h={54}/><Skeleton h={54}/></div>
        : reportsError ? <div className="callout callout-error" role="alert"><AlertTriangle size={17}/><span>{reportsError} <button className="link-btn" onClick={loadReports}>Retry</button></span></div>
        : recent.length === 0 ? <EmptyState icon={FolderGit2} title="No analyses yet" action={<Link className="btn btn-primary" to="/app/analyze">Analyze your first project <ArrowRight size={16}/></Link>}>Your completed reports will appear here.</EmptyState>
        : <ul className="recent">{recent.slice(0, 5).map(r => <li key={r.job_id}><Link to={`/app/reports/${r.job_id}`} className="recent-row">
            <span className="file-ic"><FileArchive size={18}/></span>
            <span className="recent-main"><strong>{r.project_name}</strong><small>{timeAgo(r.created_at)} · {plural(r.findings ?? 0, 'finding')}</small></span>
            <Badge tone={r.status === 'completed' ? 'success' : 'danger'} dot>{r.status}</Badge><ArrowRight size={16} className="dim"/></Link></li>)}</ul>}
    </section>
  </>
}

function Stat({ label, value, icon: Icon, tone = 'brand' }) {
  return <div className="stat"><span className={cls('stat-ic', `tone-${tone}`)}><Icon size={18}/></span><div><span className="stat-label">{label}</span>{value === null ? <Skeleton h={28} w={60}/> : <strong>{value}</strong>}</div></div>
}
