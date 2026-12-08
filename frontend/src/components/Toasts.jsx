import { createContext, useCallback, useContext, useMemo, useState } from 'react'
import { AlertCircle, CheckCircle2, Info, X } from 'lucide-react'

const Ctx = createContext(() => {})
let id = 0

export function ToastProvider({ children }) {
  const [items, setItems] = useState([])
  const dismiss = useCallback(i => setItems(list => list.filter(t => t.id !== i)), [])
  const push = useCallback((message, tone = 'info', ms = 5000) => {
    const t = { id: ++id, message, tone }
    setItems(list => [...list.slice(-3), t])
    if (ms) setTimeout(() => dismiss(t.id), ms)
  }, [dismiss])
  const api = useMemo(() => ({ info: m => push(m, 'info'), success: m => push(m, 'success'), error: m => push(m, 'error', 8000) }), [push])
  return <Ctx.Provider value={api}>
    {children}
    <div className="toasts" role="region" aria-label="Notifications">
      {items.map(t => {
        const Icon = t.tone === 'success' ? CheckCircle2 : t.tone === 'error' ? AlertCircle : Info
        return <div key={t.id} className={`toast toast-${t.tone}`} role={t.tone === 'error' ? 'alert' : 'status'}>
          <Icon size={18}/><span>{t.message}</span><button onClick={() => dismiss(t.id)} aria-label="Dismiss notification"><X size={15}/></button>
        </div>
      })}
    </div>
  </Ctx.Provider>
}
export const useToast = () => useContext(Ctx)
