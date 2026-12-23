import { useEffect, useState, type FormEvent } from 'react'
import { Link, useParams } from 'react-router-dom'
import {
  api,
  errorMessage,
  type Customer,
  type Reward,
  type Transaction,
} from '../api'
import { formatDate, parseMoneyToCents } from '../format'

type Detail = { customer: Customer; transactions: Transaction[]; rewards: Reward[] }
type Feedback = { kind: 'ok' | 'error'; text: string }

export default function CustomerDetail() {
  const { id } = useParams()
  const customerId = Number(id)

  const [detail, setDetail] = useState<Detail | null>(null)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [reloadKey, setReloadKey] = useState(0)
  const [amount, setAmount] = useState('')
  const [feedback, setFeedback] = useState<Feedback | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    let cancelled = false
    Promise.all([
      api.getCustomer(customerId),
      api.listTransactions(customerId),
      api.listRewards(),
    ])
      .then(([customer, transactions, rewards]) => {
        if (!cancelled) setDetail({ customer, transactions, rewards })
      })
      .catch((err) => {
        if (!cancelled) setLoadError(errorMessage(err))
      })
    return () => {
      cancelled = true
    }
  }, [customerId, reloadKey])

  async function handlePurchase(event: FormEvent) {
    event.preventDefault()
    const cents = parseMoneyToCents(amount)
    if (cents === null || cents <= 0) {
      setFeedback({ kind: 'error', text: 'Ingresá un monto válido, por ejemplo 1250,50' })
      return
    }
    setBusy(true)
    setFeedback(null)
    try {
      const entry = await api.registerPurchase(customerId, cents)
      setFeedback({
        kind: 'ok',
        text: `Compra registrada: ${entry.transaction.points} puntos sumados.`,
      })
      setAmount('')
      setReloadKey((k) => k + 1)
    } catch (err) {
      setFeedback({ kind: 'error', text: errorMessage(err) })
    } finally {
      setBusy(false)
    }
  }

  async function handleRedeem(reward: Reward) {
    if (!window.confirm(`¿Canjear "${reward.name}" por ${reward.cost_points} puntos?`)) return
    setBusy(true)
    setFeedback(null)
    try {
      const entry = await api.redeemReward(customerId, reward.id)
      setFeedback({
        kind: 'ok',
        text: `Canje realizado. Saldo actual: ${entry.balance} puntos.`,
      })
      setReloadKey((k) => k + 1)
    } catch (err) {
      setFeedback({ kind: 'error', text: errorMessage(err) })
    } finally {
      setBusy(false)
    }
  }

  if (loadError) {
    return (
      <div className="stack">
        <p className="error">{loadError}</p>
        <Link to="/customers">← Volver a clientes</Link>
      </div>
    )
  }
  if (!detail) return <p className="muted">Cargando…</p>

  const { customer, transactions, rewards } = detail

  return (
    <div className="stack">
      <Link to="/customers">← Clientes</Link>

      <div className="card header-card">
        <div>
          <h1>{customer.name}</h1>
          <p className="muted">
            {[customer.email, customer.phone].filter(Boolean).join(' · ') || 'Sin datos de contacto'}
          </p>
        </div>
        <div className="balance">
          <span className="balance-value">{customer.balance}</span>
          <span className="muted">puntos</span>
        </div>
      </div>

      {feedback && (
        <p className={feedback.kind === 'ok' ? 'notice ok' : 'notice error-box'}>{feedback.text}</p>
      )}

      <form className="card row-form" onSubmit={handlePurchase}>
        <label>
          Registrar compra (monto en pesos)
          <input
            inputMode="decimal"
            placeholder="1250,50"
            value={amount}
            onChange={(e) => setAmount(e.target.value)}
            required
          />
        </label>
        <button type="submit" disabled={busy}>
          Sumar puntos
        </button>
      </form>

      <div className="card">
        <h2>Premios disponibles</h2>
        {rewards.length === 0 && (
          <p className="muted">
            No hay premios activos. <Link to="/rewards">Creá uno</Link>.
          </p>
        )}
        <ul className="reward-list">
          {rewards.map((reward) => (
            <li key={reward.id}>
              <div>
                <strong>{reward.name}</strong>
                {reward.description && <p className="muted small">{reward.description}</p>}
              </div>
              <div className="reward-action">
                <span className="badge">{reward.cost_points} pts</span>
                <button
                  disabled={busy || customer.balance < reward.cost_points}
                  onClick={() => handleRedeem(reward)}
                >
                  Canjear
                </button>
              </div>
            </li>
          ))}
        </ul>
      </div>

      <div className="card">
        <h2>Historial</h2>
        {transactions.length === 0 ? (
          <p className="muted">Todavía no hay movimientos.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Fecha</th>
                  <th>Detalle</th>
                  <th className="num">Puntos</th>
                </tr>
              </thead>
              <tbody>
                {transactions.map((t) => (
                  <tr key={t.id}>
                    <td>{formatDate(t.created_at)}</td>
                    <td>{t.reason}</td>
                    <td className={`num ${t.points >= 0 ? 'pos' : 'neg'}`}>
                      {t.points > 0 ? `+${t.points}` : t.points}
                    </td>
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