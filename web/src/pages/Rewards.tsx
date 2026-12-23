import { useEffect, useState, type FormEvent } from 'react'
import { api, errorMessage, type Reward } from '../api'
import { formatMoney, parseMoneyToCents } from '../format'

export default function Rewards() {
  const [rewards, setRewards] = useState<Reward[] | null>(null)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [reloadKey, setReloadKey] = useState(0)

  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [cost, setCost] = useState('')
  const [formError, setFormError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  const [centsPerPoint, setCentsPerPoint] = useState<number | null>(null)
  const [spend, setSpend] = useState('')
  const [programMessage, setProgramMessage] = useState<{ ok: boolean; text: string } | null>(
    null,
  )

  useEffect(() => {
    let cancelled = false
    api
      .listRewards(true)
      .then((data) => {
        if (!cancelled) setRewards(data)
      })
      .catch((err) => {
        if (!cancelled) setLoadError(errorMessage(err))
      })
    return () => {
      cancelled = true
    }
  }, [reloadKey])

  useEffect(() => {
    let cancelled = false
    api
      .getProgram()
      .then((program) => {
        if (cancelled) return
        setCentsPerPoint(program.cents_per_point)
        setSpend(String(program.cents_per_point / 100).replace('.', ','))
      })
      .catch((err) => {
        if (!cancelled) setProgramMessage({ ok: false, text: errorMessage(err) })
      })
    return () => {
      cancelled = true
    }
  }, [])

  async function handleCreate(event: FormEvent) {
    event.preventDefault()
    setFormError(null)
    setSubmitting(true)
    try {
      await api.createReward({
        name,
        description: description || undefined,
        cost_points: Number(cost),
      })
      setName('')
      setDescription('')
      setCost('')
      setReloadKey((k) => k + 1)
    } catch (err) {
      setFormError(errorMessage(err))
    } finally {
      setSubmitting(false)
    }
  }

  async function toggleActive(reward: Reward) {
    try {
      await api.updateReward(reward.id, { active: !reward.active })
      setReloadKey((k) => k + 1)
    } catch (err) {
      setLoadError(errorMessage(err))
    }
  }

  async function handleProgram(event: FormEvent) {
    event.preventDefault()
    setProgramMessage(null)
    const cents = parseMoneyToCents(spend)
    if (cents === null || cents <= 0) {
      setProgramMessage({ ok: false, text: 'Ingresá un monto válido, por ejemplo 100' })
      return
    }
    try {
      const program = await api.updateProgram(cents)
      setCentsPerPoint(program.cents_per_point)
      setProgramMessage({ ok: true, text: 'Regla actualizada.' })
    } catch (err) {
      setProgramMessage({ ok: false, text: errorMessage(err) })
    }
  }

  return (
    <div className="stack">
      <h1>Premios</h1>

      <form className="card row-form" onSubmit={handleProgram}>
        <label>
          Pesos que hay que gastar para ganar 1 punto
          <input
            inputMode="decimal"
            value={spend}
            onChange={(e) => setSpend(e.target.value)}
            required
          />
        </label>
        <button type="submit">Guardar regla</button>
        {centsPerPoint !== null && (
          <p className="muted small full">
            Hoy: 1 punto cada {formatMoney(centsPerPoint)}.
          </p>
        )}
        {programMessage && (
          <p className={programMessage.ok ? 'notice ok full' : 'error full'}>
            {programMessage.text}
          </p>
        )}
      </form>

      <form className="card grid-form" onSubmit={handleCreate}>
        <label>
          Nombre
          <input value={name} onChange={(e) => setName(e.target.value)} required />
        </label>
        <label>
          Descripción (opcional)
          <input value={description} onChange={(e) => setDescription(e.target.value)} />
        </label>
        <label>
          Costo en puntos
          <input
            type="number"
            min={1}
            step={1}
            value={cost}
            onChange={(e) => setCost(e.target.value)}
            required
          />
        </label>
        <button type="submit" disabled={submitting}>
          {submitting ? 'Guardando…' : 'Crear premio'}
        </button>
        {formError && <p className="error full">{formError}</p>}
      </form>

      <div className="card">
        {loadError && <p className="error">{loadError}</p>}
        {!rewards && !loadError && <p className="muted">Cargando…</p>}
        {rewards && rewards.length === 0 && (
          <p className="muted">Todavía no hay premios. Creá el primero arriba.</p>
        )}
        {rewards && rewards.length > 0 && (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Premio</th>
                  <th className="num">Costo</th>
                  <th>Estado</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {rewards.map((r) => (
                  <tr key={r.id} className={r.active ? '' : 'inactive'}>
                    <td>
                      <strong>{r.name}</strong>
                      {r.description && <p className="muted small">{r.description}</p>}
                    </td>
                    <td className="num">{r.cost_points} pts</td>
                    <td>{r.active ? 'Activo' : 'Desactivado'}</td>
                    <td className="num">
                      <button className="secondary" onClick={() => toggleActive(r)}>
                        {r.active ? 'Desactivar' : 'Activar'}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <p className="muted small">
          Los premios no se borran, se desactivan, para conservar el historial de canjes.
        </p>
      </div>
    </div>
  )
}