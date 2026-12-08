import { AlertCircle, ArrowDownToLine, ArrowRight, FileArchive, FileText, RefreshCw, Search, Zap } from 'lucide-react'
import { useMemo, useState } from 'react'
import { Badge, EmptyState, PageHeader, Skeleton, Spinner } from '../components/ui'
import { prettyDate } from '../lib/format'
import { Link, usePageTitle } from '../lib/router'
import { useWorkspace } from '../lib/workspace'

export default function Reports() {
  usePageTitle('Reports')
  const { recent, reportsLoading, reportsError, loadReports, downloadReport } = useWorkspace()
  const [q, setQ] = useState('')
  const rows = useMemo(() => recent.filter(r => `${r.project_name} ${r.job_id}`.toLowerCase().includes(q.trim().toLowerCase())), [recent, q])
  return <>
    <PageHeader eyebrow="Library" title="Reports" description="Every analysis you have run. Open one any time to review it again."
      actions={<><button className="btn btn-secondary btn-sm" onClick={loadReports} disabled={reportsLoading}>{reportsLoading ? <Spinner size={15}/> : <RefreshCw size={15}/>} Refresh</button><Link className="btn btn-primary btn-sm" to="/app/analyze"><Zap size={15}/> New analysis</Link></>}/>
    {reportsError && <div className="callout callout-error" role="alert"><AlertCircle size={17}/><span>{reportsError}</span></div>}
    <section className="card flush">
      {recent.length > 0 && <div className="table-bar"><label className="search"><Search size={16}/><input value={q} onChange={e => setQ(e.target.value)} placeholder="Search reports" aria-label="Search reports"/></label><span className="dim">{rows.length} of {recent.length}</span></div>}
      {reportsLoading && !recent.length ? <div className="list-skel pad"><Skeleton h={48}/><Skeleton h={48}/><Skeleton h={48}/></div>
        : !recent.length ? <EmptyState icon={FileText} title="No reports yet" action={<Link className="btn btn-primary" to="/app/analyze">Analyze a project <ArrowRight size={16}/></Link>}>Run your first analysis and it will appear here.</EmptyState>
        : rows.length === 0 ? <EmptyState icon={Search} title="No matches">No reports match “{q}”.</EmptyState>
        : <div className="table-wrap"><table><thead><tr><th>Project</th><th>Status</th><th className="num">Findings</th><th>Tests</th><th>Date</th><th><span className="sr-only">Actions</span></th></tr></thead>
          <tbody>{rows.map(r => <tr key={r.job_id}>
            <td><Link to={`/app/reports/${r.job_id}`} className="proj"><span className="file-ic"><FileArchive size={17}/></span><span><strong>{r.project_name}</strong><small>{r.job_id}</small></span></Link></td>
            <td><Badge tone={r.status === 'completed' ? 'success' : 'danger'} dot>{r.status}</Badge></td>
            <td className="num">{r.findings ?? 0}</td>
            <td><span className="t-ok">{r.passed ?? 0} passed</span> <span className="dim">/</span> <span className={r.failed ? 't-bad' : 'dim'}>{r.failed ?? 0} failed</span></td>
            <td className="nowrap">{prettyDate(r.created_at)}</td>
            <td className="actions"><Link className="btn btn-ghost btn-sm" to={`/app/reports/${r.job_id}`}>Open</Link>{r.report_id && <button className="btn btn-ghost btn-sm" onClick={() => downloadReport('pdf', r.report_id, r.project_name)} aria-label={`Download PDF for ${r.project_name}`}><ArrowDownToLine size={14}/> PDF</button>}</td>
          </tr>)}</tbody></table></div>}
    </section>
  </>
}
