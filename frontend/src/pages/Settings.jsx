import { LogOut, Monitor, Moon, Sun } from 'lucide-react'
import { Modal, Segmented, Switch } from '../components/ui'
import { API } from '../lib/config'
import { useSession } from '../lib/session'

export default function SettingsDialog({ onClose }) {
  const { user, signOut, theme, setTheme, prefs, setPrefs } = useSession()
  const set = (k, v) => setPrefs({ ...prefs, [k]: v })
  return <Modal title="Settings" eyebrow="Preferences" onClose={onClose} footer={<><span className="dim">Saved in this browser.</span><button className="btn btn-primary" onClick={onClose}>Done</button></>}>
    <section className="set-sec"><h3>Appearance</h3><p>Choose how CodeLens looks on this device.</p>
      <Segmented label="Color theme" value={theme} onChange={setTheme} options={[['light', 'Light', Sun], ['dark', 'Dark', Moon], ['system', 'System', Monitor]]}/></section>
    <section className="set-sec set-row"><div><h3>Compact layout</h3><p>Tighter spacing to show more on screen.</p></div><Switch label="Compact layout" checked={prefs.compact} onChange={v => set('compact', v)}/></section>
    <section className="set-sec"><h3>Accessibility</h3>
      <p>Text size</p><Segmented label="Text size" value={prefs.size} onChange={v => set('size', v)} options={[['md', 'Default'], ['lg', 'Large'], ['xl', 'Extra large']]}/>
      <p>Contrast</p><Segmented label="Contrast" value={prefs.contrast} onChange={v => set('contrast', v)} options={[['normal', 'Standard'], ['high', 'High']]}/>
      <p>Animations</p><Segmented label="Animations" value={prefs.motion} onChange={v => set('motion', v)} options={[['full', 'On'], ['reduce', 'Reduced']]}/></section>
    <section className="set-sec"><h3>Account</h3><p>Signed in as <strong>{user?.email || user?.username}</strong></p><button className="btn btn-secondary btn-sm" onClick={signOut}><LogOut size={15}/> Sign out</button></section>
    <section className="set-sec"><h3>Connection</h3><p>API endpoint used by this app</p><code className="endpoint">{API}</code></section>
  </Modal>
}
