import { API } from './config'
import { authHeaders } from './auth'

export class ApiError extends Error {
  constructor(message, status) { super(message); this.status = status }
}

function messageFrom(data, status) {
  const d = data?.detail ?? data?.message
  if (typeof d === 'string') return d
  if (Array.isArray(d)) return d.map(x => x.msg || JSON.stringify(x)).join('; ')
  if (d && typeof d === 'object') return d.message || JSON.stringify(d)
  if (status === 401 || status === 403) return 'Your session has expired. Please sign in again.'
  if (status === 413) return 'That file is too large for the server.'
  if (status >= 500) return `The analysis service reported an error (${status}). Please try again in a moment.`
  return `Request failed (${status}).`
}

export async function api(path, { json, ...options } = {}) {
  const headers = new Headers(options.headers || {})
  const auth = await authHeaders()
  Object.entries(auth).forEach(([k, v]) => headers.set(k, v))
  if (json !== undefined) { headers.set('Content-Type', 'application/json'); options.body = JSON.stringify(json) }
  let res
  try { res = await fetch(`${API}${path}`, { ...options, headers }) }
  catch (e) {
    if (e.name === 'AbortError') throw e
    throw new ApiError('Cannot reach the CodeLens API. Check your connection and that the services are running.', 0)
  }
  return res
}

export async function apiJson(path, options) {
  const res = await api(path, options)
  const data = await res.json().catch(() => ({}))
  if (!res.ok) throw new ApiError(messageFrom(data, res.status), res.status)
  return data
}

export async function apiBlob(path) {
  const res = await api(path)
  if (!res.ok) throw new ApiError(`Could not download the file (${res.status}).`, res.status)
  return res.blob()
}
