import { useEffect, useState, type FormEvent } from 'react'
import { Navigate } from 'react-router-dom'
import { api, errorMessage } from '../api'
import { useAuth } from '../auth'

export default function Login() {
  const { merchant, login, register } = useAuth()
  const [canRegister, setCanRegister] = useState(false)
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    let cancelled = false
    api
      .registrationStatus()
      .then((status) => {
        if (!cancelled) setCanRegister(status.open)
      })
      .catch(() => {
        // Sin respuesta del servidor se deja solo el ingreso.
      })
    return () => {
      cancelled = true
    }
  }, [])

  if (merchant) return <Navigate to="/" replace />

  const activeMode = canRegister ? mode : 'login'

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    setSubmitting(true)
    try {
      if (activeMode === 'login') await login(email, password)
      else await register(name, email, password)
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <main className="auth-page">
      <form className="card auth-card" onSubmit={handleSubmit}>
        <h1>Loyalty</h1>
        <p className="muted">
          {activeMode === 'login' ? 'Ingresá a tu comercio' : 'Creá la cuenta de tu comercio'}
        </p>

        {activeMode === 'register' && (
          <label>
            Nombre del comercio
            <input value={name} onChange={(e) => setName(e.target.value)} required />
          </label>
        )}
        <label>
          Email
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
        </label>
        <label>
          Contraseña
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            minLength={8}
            required
          />
        </label>

        {error && <p className="error">{error}</p>}

        <button type="submit" disabled={submitting}>
          {submitting ? 'Un momento…' : activeMode === 'login' ? 'Ingresar' : 'Crear cuenta'}
        </button>

        {canRegister && (
          <button
            type="button"
            className="link"
            onClick={() => {
              setMode(activeMode === 'login' ? 'register' : 'login')
              setError(null)
            }}
          >
            {activeMode === 'login' ? '¿No tenés cuenta? Registrate' : 'Ya tengo cuenta'}
          </button>
        )}
      </form>
    </main>
  )
}