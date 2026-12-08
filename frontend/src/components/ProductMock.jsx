import { CheckCircle2, ShieldCheck } from 'lucide-react'

/* Static illustration of a finding, used on the landing and auth pages. */
export default function ProductMock({ compact }) {
  return <div className="mock" aria-hidden="true">
    <div className="mock-window">
      <div className="mock-bar"><span className="dots"><i/><i/><i/></span><span className="mock-file">inventory.py</span><span className="mock-lang">Python</span></div>
      <pre className="mock-code"><code>{`  `}<b>01</b> <em className="k">import</em> sqlite3{'\n'}
{`  `}<b>02</b>{'\n'}
{`  `}<b>03</b> <em className="k">def</em> <em className="f">find_item</em>(db, name):{'\n'}
<span className="hl hl-med">{`  `}<b>04</b>   q = <em className="s">"SELECT * FROM items WHERE name='%s'"</em> % name{'\n'}</span>
{`  `}<b>05</b>   <em className="k">return</em> db.execute(q).fetchall(){'\n'}
{`  `}<b>06</b>{'\n'}
{`  `}<b>07</b> <em className="k">def</em> <em className="f">load_filter</em>(text):{'\n'}
<span className="hl hl-high">{`  `}<b>08</b>   <em className="k">return</em> <em className="e">eval</em>(text)</span></code></pre>
      <div className="mock-find">
        <div className="mock-find-top"><span className="sev sev-high">high</span><span>Bandit · B307</span><span className="mono dim">inventory.py:08</span></div>
        <strong>Use of eval() on user-controlled input</strong>
        <p>Parse the value with a safe parser or map it explicitly to allowed operations.</p>
      </div>
    </div>
    <div className="mock-chip mock-chip-a"><ShieldCheck size={16}/><span><strong>2 security findings</strong><small>Bandit</small></span></div>
    <div className="mock-chip mock-chip-b"><CheckCircle2 size={16}/><span><strong>48 tests passed</strong><small>82% coverage</small></span></div>
  </div>
}
