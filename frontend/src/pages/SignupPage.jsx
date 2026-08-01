import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Button } from '../components/common/Button'
import { register } from '../services/api/auth'
import { ROUTES } from '../constants/routes'

export function SignupPage() {
  const navigate = useNavigate()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [role, setRole] = useState('INVESTIGATOR')
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(false)
  const submit = async (event) => { event.preventDefault(); setLoading(true); setError(null); try { await register({ username, password, role }); navigate(ROUTES.dashboard, { replace: true }) } catch (requestError) { setError(requestError.response?.data?.detail ?? 'Registration failed.') } finally { setLoading(false) } }
  return <main className="mx-auto flex min-h-screen max-w-md items-center px-6"><form onSubmit={submit} className="w-full border border-line bg-panel p-6"><p className="technical-label text-system">Authorized access</p><h1 className="mt-3 text-2xl font-semibold text-ink">Create account</h1><p className="mt-2 text-sm text-muted">Administrator roles can only be assigned through protected administration.</p><label className="mt-6 block text-sm text-muted">Username<input required minLength="3" value={username} onChange={(event) => setUsername(event.target.value)} className="mt-2 w-full border border-line bg-base px-3 py-2 text-ink" /></label><label className="mt-4 block text-sm text-muted">Password<input required minLength="8" type="password" value={password} onChange={(event) => setPassword(event.target.value)} className="mt-2 w-full border border-line bg-base px-3 py-2 text-ink" /></label><label className="mt-4 block text-sm text-muted">Access role<select value={role} onChange={(event) => setRole(event.target.value)} className="mt-2 w-full border border-line bg-base px-3 py-2 text-ink"><option value="INVESTIGATOR">Investigator</option><option value="VIEWER">Viewer</option></select></label>{error && <p className="mt-4 text-sm text-evidence">{error}</p>}<Button className="mt-6 w-full" type="submit" disabled={loading}>{loading ? 'Creating account...' : 'Create account'}</Button><p className="mt-5 text-center text-sm text-muted">Already registered? <Link className="text-system hover:text-ink" to={ROUTES.login}>Sign in</Link></p></form></main>
}
