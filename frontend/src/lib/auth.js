import { AUTH_MODE, COGNITO_CLIENT_ID, COGNITO_POOL_ID, COGNITO_READY } from './config'

/* Auth provider abstraction.
   - "cognito": Amazon Cognito through AWS Amplify (loaded lazily so it stays out of the main bundle).
   - "demo":    browser-only accounts for local UI testing. NOT real authentication. */

let amplifyPromise
const amplify = () => {
  if (!amplifyPromise) {
    amplifyPromise = Promise.all([import('aws-amplify'), import('aws-amplify/auth')]).then(([core, auth]) => {
      core.Amplify.configure({
        Auth: { Cognito: { userPoolId: COGNITO_POOL_ID, userPoolClientId: COGNITO_CLIENT_ID, loginWith: { email: true }, signUpVerificationMethod: 'code' } }
      })
      return auth
    })
  }
  return amplifyPromise
}

const readJson = (key, fallback) => { try { return JSON.parse(localStorage.getItem(key) || 'null') ?? fallback } catch { return fallback } }
export const demoUser = () => readJson('codelens-demo-user', null)

const toHex = buf => [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, '0')).join('')
async function sha(text) { return toHex(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text))) }
async function pbkdf2(password, salt) {
  const key = await crypto.subtle.importKey('raw', new TextEncoder().encode(password), 'PBKDF2', false, ['deriveBits'])
  const bits = await crypto.subtle.deriveBits({ name: 'PBKDF2', hash: 'SHA-256', salt: new TextEncoder().encode(salt), iterations: 100000 }, key, 256)
  return toHex(bits)
}

export async function authHeaders() {
  if (AUTH_MODE === 'cognito') {
    const { fetchAuthSession } = await amplify()
    const session = await fetchAuthSession()
    const token = session.tokens?.accessToken?.toString()
    return token ? { Authorization: `Bearer ${token}` } : {}
  }
  return { 'X-User-Id': demoUser()?.email || 'demo-user' }
}

export const authReady = AUTH_MODE === 'demo' || COGNITO_READY

export async function restoreSession() {
  if (AUTH_MODE === 'demo') return demoUser()
  if (!COGNITO_READY) return null
  try {
    const { getCurrentUser, fetchAuthSession } = await amplify()
    const current = await getCurrentUser()
    const session = await fetchAuthSession()
    if (!session.tokens?.accessToken) return null
    return { username: current.username, email: session.tokens.idToken?.payload?.email || current.signInDetails?.loginId, name: session.tokens.idToken?.payload?.name }
  } catch { return null }
}

export async function signUpUser({ email, password, name }) {
  const e = email.trim()
  if (AUTH_MODE === 'demo') {
    const accounts = readJson('codelens-demo-accounts', {})
    const key = e.toLowerCase()
    if (accounts[key]) throw new Error('An account with this email already exists. Sign in instead.')
    const salt = toHex(crypto.getRandomValues(new Uint8Array(16)))
    accounts[key] = { name: name.trim(), salt, hash: await pbkdf2(password, salt) }
    localStorage.setItem('codelens-demo-accounts', JSON.stringify(accounts))
    return { next: 'login', message: 'Account created. Sign in to continue.' }
  }
  const { signUp } = await amplify()
  await signUp({ username: e, password, options: { userAttributes: { email: e, name: name.trim() } } })
  return { next: 'confirm', message: 'We sent a verification code to your email address.' }
}

export async function signInUser({ email, password }) {
  const e = email.trim()
  if (AUTH_MODE === 'demo') {
    const accounts = readJson('codelens-demo-accounts', {})
    const key = e.toLowerCase()
    const acct = accounts[key]
    const ok = acct && (acct.salt ? acct.hash === await pbkdf2(password, acct.salt) : acct.hash === await sha(password))
    if (!ok) throw new Error('Incorrect email or password.')
    const user = { username: key, email: key, name: acct.name }
    localStorage.setItem('codelens-demo-user', JSON.stringify(user))
    return user
  }
  const { signIn, getCurrentUser, fetchAuthSession } = await amplify()
  try { await signIn({ username: e, password }) } catch (err) { if (err.name !== 'UserAlreadyAuthenticatedException') throw err }
  const current = await getCurrentUser()
  const session = await fetchAuthSession()
  if (!session.tokens?.accessToken) throw new Error('Unable to establish a secure session.')
  return { username: current.username, email: session.tokens.idToken?.payload?.email || e, name: session.tokens.idToken?.payload?.name }
}

export async function confirmUser({ email, code }) { const { confirmSignUp } = await amplify(); await confirmSignUp({ username: email.trim(), confirmationCode: code.trim() }) }
export async function resendCode({ email }) { const { resendSignUpCode } = await amplify(); await resendSignUpCode({ username: email.trim() }) }
export async function startReset({ email }) { const { resetPassword } = await amplify(); await resetPassword({ username: email.trim() }) }
export async function finishReset({ email, code, newPassword }) { const { confirmResetPassword } = await amplify(); await confirmResetPassword({ username: email.trim(), confirmationCode: code.trim(), newPassword }) }

export async function signOutUser() {
  if (AUTH_MODE === 'demo') { localStorage.removeItem('codelens-demo-user'); return }
  const { signOut } = await amplify()
  await signOut()
}
