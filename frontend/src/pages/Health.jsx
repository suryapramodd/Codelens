import { Activity, CheckCircle2, RefreshCw, XCircle } from 'lucide-react'
import { Badge, EmptyState, PageHeader, Spinner } from '../components/ui'
import { cls } from '../lib/format'
import { usePageTitle } from '../lib/router'
import { useWorkspace } from '../lib/workspace'

export default function Health() {
  usePageTitle('System health')
  const { services, gateway, healthLoading, refreshHealth } = useWorkspace()
  const entries = Object.entries(services)
  const up = entries.filter(([, v]) => v?.reachable).length
  return <>
    <PageHeader eyebrow="Infrastructure" title="System health" description="Live reachability checks for the API gateway and the services behind it."
      actions={<button className="btn btn-secondary btn-sm" onClick={refreshHealth} disabled={healthLoading}>{healthLoading ? <Spinner size={15}/> : <RefreshCw size={15}/>} Refresh</button>}/>
    <div className={cls('banner', gateway === true ? 'ok' : gateway === false ? 'bad' : '')} role="status">
      <span className="banner-ic">{gateway === false ? <XCircle size={24}/> : <Activity size={24}/>}</span>
      <div><strong>{gateway === true ? 'All systems operational' : gateway === false ? 'Some services are unreachable' : 'Checking services…'}</strong>
        <p>{gateway === true ? `${up} of ${entries.length} services are responding.` : gateway === false ? 'Check that the API gateway and its services are running.' : 'Contacting the API gateway.'}</p></div>
    </div>
    <section className="card flush"><div className="card-head pad"><div><h2>Services</h2><p>Health reported by the API gateway · refreshes every minute</p></div><span className="count">{up}/{entries.length || '—'}</span></div>
      {entries.length ? <ul className="svc">{entries.map(([name, v]) => <li key={name}><span className={cls('dot', v?.reachable ? 'online' : 'offline')}/><div><strong>{name.replace(/_/g, ' ')}</strong><small>HTTP health endpoint</small></div>
        <Badge tone={v?.reachable ? 'success' : 'danger'}>{v?.reachable ? <><CheckCircle2 size={13}/> Healthy</> : <><XCircle size={13}/> Unreachable</>}</Badge><code>{v?.status_code || '—'}</code></li>)}</ul>
        : <EmptyState icon={Activity} title="No service data">Connect to the API gateway to see service health.</EmptyState>}
    </section>
  </>
}
