import { Compass } from 'lucide-react'
import { Brand } from '../components/Brand'
import { Link, usePageTitle } from '../lib/router'

export default function NotFound({ inApp }) {
  usePageTitle('Page not found')
  return <div className={inApp ? 'nf nf-inline' : 'nf'}>
    {!inApp && <Brand/>}
    <div className="empty-icon big"><Compass size={28}/></div>
    <h1>Page not found</h1>
    <p>The page you are looking for does not exist or has moved.</p>
    <div className="row"><Link className="btn btn-primary" to={inApp ? '/app' : '/'}>{inApp ? 'Back to dashboard' : 'Go to home'}</Link></div>
  </div>
}
