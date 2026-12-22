import { useAuth } from '../auth'

export default function Home() {
  const { merchant, logout } = useAuth()

  return (
    <main className="page">
      <div className="card">
        <h1>Hola, {merchant?.name}</h1>
        <p className="muted">{merchant?.email}</p>
        <button onClick={logout}>Salir</button>
      </div>
    </main>
  )
}