import { useEffect, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { api, errorMessage, type Customer } from '../api'
import { formatDate } from '../format'

export default function Customers() {
  const [customers, setCustomers] = useState<Customer[] | null>(null)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [reloadKey, setReloadKey] = useState(0)
  const [query, setQuery] = useState('')

  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [phone, setPhone] = useState('')
  const [formError, setFormError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    let cancelled = false
    api
      .listCustomers()
      .then((data) => {
        if (!cancelled) setCustomers(data)
      })
      .catch((err) => {
        if (!cancelled) setLoadError(errorMessage(err))
      })
    return () => {
      cancelled = true
    }
  }, [reloadKey])

  async function handleCreate(event: FormEvent) {
    event.preventDefault()
    setFormError(null)
    setSubmitting(true)
    try {
      await api.createCustomer({
        name,
        email: email || undefined,
        phone: phone || undefined,
      })
      setName('')
      setEmail('')
      setPhone('')
      setReloadKey((k) => k + 1)
    } catch (err) {
      setFormError(errorMessage(err))
    } finally {
      setSubmitting(false)
    }
  }

  const term = query.trim().toLowerCase()
  const visible = (customers ?? []).filter(
    (c) =>
      !term ||
      c.name.toLowerCase().includes(term) ||
      (c.email ?? '').toLowerCase().includes(term),
  )

  return (
    <div className="stack">
      <h1>Clientes</h1>

      <form className="card grid-form" onSubmit={handleCreate}>
        <label>
          Nombre
          <input value={name} onChange={(e) => setName(e.target.value)} required />
        </label>
        <label>
          Email (opcional)
          <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} />
        </label>
        <label>
          Teléfono (opcional)
          <input value={phone} onChange={(e) => setPhone(e.target.value)} />
        </label>
        <button type="submit" disabled={submitting}>
          {submitting ? 'Guardando…' : 'Agregar cliente'}
        </button>
        {formError && <p className="error full">{formError}</p>}
      </form>

      <div className="card">
        <input
          className="search"
          placeholder="Buscar por nombre o email"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />

        {loadError && <p className="error">{loadError}</p>}
        {!customers && !loadError && <p className="muted">Cargando…</p>}
        {customers && customers.length === 0 && (
          <p className="muted">Todavía no hay clientes. Agregá el primero arriba.</p>
        )}
        {customers && customers.length > 0 && visible.length === 0 && (
          <p className="muted">Ningún cliente coincide con la búsqueda.</p>
        )}

        {visible.length > 0 && (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Nombre</th>
                  <th>Contacto</th>
                  <th className="num">Puntos</th>
                  <th>Alta</th>
                </tr>
              </thead>
              <tbody>
                {visible.map((c) => (
                  <tr key={c.id}>
                    <td>
                      <Link to={`/customers/${c.id}`}>{c.name}</Link>
                    </td>
                    <td>{c.email ?? c.phone ?? '—'}</td>
                    <td className="num">{c.balance}</td>
                    <td>{formatDate(c.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}