import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { Button } from '../components/common/Button'
import { login } from '../services/api/auth'
import { ROUTES } from '../constants/routes'

export function LoginPage() {
  const navigate = useNavigate()
  const location = useLocation()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(false)
  const submit = async (event) => {
    event.preventDefault(); setLoading(true); setError(null)
    try { await login({ username, password }); navigate(location.state?.from ?? ROUTES.dashboard, { replace: true }) } catch (requestError) { setError(requestError.response?.data?.detail ?? 'Authentication failed.') } finally { setLoading(false) }
  }
  return <main className="mx-auto flex min-h-screen max-w-md items-center px-6"><form onSubmit={submit} className="w-full border border-line bg-panel p-6"><p className="technical-label text-system">Authorized access</p><h1 className="mt-3 text-2xl font-semibold text-ink">Sign in</h1><label className="mt-6 block text-sm text-muted">Username<input required value={username} onChange={(event) => setUsername(event.target.value)} className="mt-2 w-full border border-line bg-base px-3 py-2 text-ink" /></label><label className="mt-4 block text-sm text-muted">Password<input required type="password" value={password} onChange={(event) => setPassword(event.target.value)} className="mt-2 w-full border border-line bg-base px-3 py-2 text-ink" /></label>{error && <p className="mt-4 text-sm text-evidence">{error}</p>}<Button className="mt-6 w-full" type="submit" disabled={loading}>{loading ? 'Signing in...' : 'Sign in'}</Button><p className="mt-5 text-center text-sm text-muted">Need an account? <Link className="text-system hover:text-ink" to={ROUTES.signup}>Create account</Link></p></form></main>
}
