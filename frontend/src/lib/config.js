const env = import.meta.env

export const API = (env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '')
export const AUTH_MODE = env.VITE_AUTH_MODE || 'cognito'
export const COGNITO_POOL_ID = env.VITE_COGNITO_USER_POOL_ID
export const COGNITO_CLIENT_ID = env.VITE_COGNITO_USER_POOL_CLIENT_ID
export const COGNITO_READY = Boolean(COGNITO_POOL_ID && COGNITO_CLIENT_ID)
export const MAX_BYTES = 20 * 1024 * 1024
export const APP_NAME = 'CodeLens'
