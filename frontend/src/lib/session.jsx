
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState
} from 'react'

import * as auth from './auth'
import {
  applyPrefs,
  applyTheme,
  getTheme,
  loadPrefs,
  savePrefs
} from './prefs'

const Ctx = createContext(null)

export const useSession = () => useContext(Ctx)

export function SessionProvider({ children }) {
  const [status, setStatus] = useState('loading')
  const [user, setUser] = useState(null)
  const [theme, setThemeState] = useState(getTheme)

  const [prefs, setPrefsState] = useState(() => {
    const p = loadPrefs()
    applyPrefs(p)
    return p
  })

  useEffect(() => {
    let alive = true

    auth.restoreSession().then(u => {
      if (!alive) return
      setUser(u)
      setStatus(u ? 'signed-in' : 'signed-out')
    }).catch(() => {
      if (!alive) return
      setUser(null)
      setStatus('signed-out')
    })

    return () => {
      alive = false
    }
  }, [])

  useEffect(() => {
    applyTheme(theme)

    if (theme !== 'system') return

    const media = window.matchMedia('(prefers-color-scheme: dark)')

    const onChange = () => {
      applyTheme('system')
    }

    media.addEventListener?.('change', onChange)

    return () => {
      media.removeEventListener?.('change', onChange)
    }
  }, [theme])

  // Update the document and React state together.
  const setTheme = useCallback(nextTheme => {
    if (!['dark', 'light', 'system'].includes(nextTheme)) return

    applyTheme(nextTheme)
    setThemeState(nextTheme)
  }, [])

  const setPrefs = useCallback(p => {
    setPrefsState(p)
    applyPrefs(p)
    savePrefs(p)
  }, [])

  const signIn = useCallback(async creds => {
    const u = await auth.signInUser(creds)
    setUser(u)
    setStatus('signed-in')
  }, [])

  const signOut = useCallback(async () => {
    try {
      await auth.signOutUser()
    } finally {
      setUser(null)
      setStatus('signed-out')
    }
  }, [])

  const value = useMemo(() => ({
    status,
    user,
    theme,
    setTheme,
    prefs,
    setPrefs,
    signIn,
    signOut
  }), [
    status,
    user,
    theme,
    setTheme,
    prefs,
    setPrefs,
    signIn,
    signOut
  ])

  return (
    <Ctx.Provider value={value}>
      {children}
    </Ctx.Provider>
  )
}
