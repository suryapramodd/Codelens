import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react'
import { api, apiBlob, apiJson } from './api'
import { download } from './format'
import { useToast } from '../components/Toasts'

const Ctx = createContext(null)
export const useWorkspace = () => useContext(Ctx)

export function WorkspaceProvider({ children }) {
  const toast = useToast()
  const [recent, setRecent] = useState([])
  const [reportsLoading, setReportsLoading] = useState(true)
  const [reportsError, setReportsError] = useState('')
  const [reportsLoaded, setReportsLoaded] = useState(false)
  const [services, setServices] = useState({})
  const [gateway, setGateway] = useState(null) // null = checking, true/false
  const [healthLoading, setHealthLoading] = useState(false)
  const cache = useRef(new Map())
  const [analysis, setAnalysis] = useState({ busy: false, stage: 0, label: '' })
  const abortRef = useRef(null)

  const loadReports = useCallback(async () => {
    setReportsLoading(true); setReportsError('')
    try {
      const data = await apiJson('/jobs')
      const jobs = Array.isArray(data.jobs) ? data.jobs : []
      setRecent(jobs
        .filter(j => j.status === 'completed' || j.status === 'failed')
        .sort((a, b) => new Date(b.created_at) - new Date(a.created_at)))
      setReportsLoaded(true)
    } catch (e) {
      setReportsError(e.message)
    } finally {
      setReportsLoading(false)
    }
  }, [])

  const refreshHealth = useCallback(async () => {
    setHealthLoading(true)
    try {
      const data = await apiJson('/services')
      setServices(data.services || {}); setGateway(Boolean(data.all_healthy))
    } catch { setGateway(false); setServices({}) } finally { setHealthLoading(false) }
  }, [])

  useEffect(() => {
    loadReports()
    const refreshWhenVisible = () => {
      if (document.visibilityState === 'visible') loadReports()
    }
    window.addEventListener('focus', refreshWhenVisible)
    document.addEventListener('visibilitychange', refreshWhenVisible)
    return () => {
      window.removeEventListener('focus', refreshWhenVisible)
      document.removeEventListener('visibilitychange', refreshWhenVisible)
    }
  }, [loadReports])
  useEffect(() => {
    refreshHealth()
    const t = setInterval(refreshHealth, 60000)
    return () => clearInterval(t)
  }, [refreshHealth])

  // Simulated progress through the pipeline stages while the single request is in flight.
  useEffect(() => {
    if (!analysis.busy) return
    const t = setInterval(() => setAnalysis(a => ({ ...a, stage: Math.min(a.stage + 1, 4) })), 6000)
    return () => clearInterval(t)
  }, [analysis.busy])

  const getReport = useCallback(async jobId => {
    if (cache.current.has(jobId)) return cache.current.get(jobId)
    const data = await apiJson(`/jobs/${encodeURIComponent(jobId)}`)
    cache.current.set(jobId, data)
    return data
  }, [])

  const runAnalysis = useCallback(async ({ mode, file, url }) => {
    const label = mode === 'zip' ? file.name : url.trim()
    const controller = new AbortController()
    abortRef.current = controller
    setAnalysis({ busy: true, stage: 0, label })
    try {
      let data
      if (mode === 'zip') {
        const body = new FormData(); body.append('file', file)
        data = await apiJson('/projects/analyze', { method: 'POST', body, signal: controller.signal })
      } else {
        data = await apiJson('/projects/analyze/github', { method: 'POST', json: { url: url.trim() }, signal: controller.signal })
      }
      cache.current.set(data.job_id, data)
      loadReports()
      return data
    } finally { setAnalysis({ busy: false, stage: 0, label: '' }); abortRef.current = null }
  }, [loadReports])

  const cancelAnalysis = useCallback(() => abortRef.current?.abort(), [])

  const downloadReport = useCallback(async (format, reportId, name) => {
    if (!reportId) { toast.error('This report has no downloadable file.'); return }
    try {
      const blob = await apiBlob(`/reports/${encodeURIComponent(reportId)}/download?format=${format}`)
      download(`codelens-${(name || 'report').replace(/[^\w.-]+/g, '_')}.${format}`, blob)
    } catch (e) { toast.error(e.message) }
  }, [toast])

  const value = useMemo(() => ({
    recent, reportsLoading, reportsError, reportsLoaded, loadReports, services, gateway, healthLoading, refreshHealth,
    analysis, runAnalysis, cancelAnalysis, getReport, downloadReport
  }), [recent, reportsLoading, reportsError, reportsLoaded, loadReports, services, gateway, healthLoading, refreshHealth, analysis, runAnalysis, cancelAnalysis, getReport, downloadReport])
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>
}
