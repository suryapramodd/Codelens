import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'

const Ctx = createContext(null)

export function Router({ children }) {
  const [path, setPath] = useState(() => window.location.pathname.replace(/\/+$/, '') || '/')
  useEffect(() => {
    const onPop = () => setPath(window.location.pathname.replace(/\/+$/, '') || '/')
    window.addEventListener('popstate', onPop)
    return () => window.removeEventListener('popstate', onPop)
  }, [])
  const navigate = useCallback((to, { replace = false } = {}) => {
    const clean = to.replace(/\/+$/, '') || '/'
    if (clean === window.location.pathname) return
    window.history[replace ? 'replaceState' : 'pushState']({}, '', to)
    setPath(to.split(/[?#]/)[0].replace(/\/+$/, '') || '/')
    window.scrollTo(0, 0)
  }, [])
  const value = useMemo(() => ({ path, navigate }), [path, navigate])
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>
}

export const useRouter = () => useContext(Ctx)

export function Link({ to, children, onClick, ...rest }) {
  const { navigate } = useRouter()
  return <a href={to} {...rest} onClick={e => {
    onClick?.(e)
    if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || rest.target === '_blank') return
    e.preventDefault(); navigate(to)
  }}>{children}</a>
}

export function usePageTitle(title) {
  useEffect(() => { document.title = title ? `${title} · CodeLens` : 'CodeLens — Python code quality, security and test reports' }, [title])
}
