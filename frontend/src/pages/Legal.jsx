import { ArrowLeft } from 'lucide-react'
import { Brand } from '../components/Brand'
import { Link, usePageTitle } from '../lib/router'

const DOCS = {
  privacy: { title: 'Privacy Policy', body: [
    ['What we handle', 'When you analyze a project, CodeLens receives the ZIP archive or the public repository you provide, plus the email address and name on your account. Source files are processed to produce your report.'],
    ['How it is used', 'Your files are used only to run the analysis you requested and to generate your reports. Reports are tied to your account and can be downloaded by you.'],
    ['Your choices', 'Only upload code you are authorized to share. Contact the operator of this deployment to request deletion of your reports and account data.'],
    ['Browser storage', 'Theme, accessibility and layout preferences are stored in your browser. They never leave your device.']
  ] },
  terms: { title: 'Terms of Use', body: [
    ['Acceptable use', 'Use CodeLens only on code you own or have permission to analyze. Do not upload malware, secrets or content you are not allowed to share.'],
    ['Results', 'Findings come from automated tools and may include false positives or miss real issues. They are provided as-is and are not a substitute for a professional security review.'],
    ['Availability', 'The service is provided without warranty and may change or be unavailable from time to time.']
  ] }
}

export default function Legal({ kind }) {
  const doc = DOCS[kind]
  usePageTitle(doc.title)
  return <div className="legal">
    <header className="legal-top"><Brand/><Link className="btn btn-ghost btn-sm" to="/"><ArrowLeft size={15}/> Back to home</Link></header>
    <main id="main" className="legal-body">
      <h1>{doc.title}</h1><p className="dim">Last updated December 2026</p>
      {doc.body.map(([h, t]) => <section key={h}><h2>{h}</h2><p>{t}</p></section>)}
      <p className="legal-note">This is a general template. The operator of this deployment should review and adapt it to their own legal requirements before publishing.</p>
    </main>
  </div>
}
