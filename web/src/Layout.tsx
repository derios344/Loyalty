import { NavLink, Outlet } from 'react-router-dom'
import { useAuth } from './auth'

export default function Layout() {
  const { merchant, logout } = useAuth()

  return (
    <>
      <header className="topbar">
        <div className="topbar-inner">
          <strong className="brand">Loyalty</strong>
          <nav>
            <NavLink to="/customers">Clientes</NavLink>
            <NavLink to="/rewards">Premios</NavLink>
          </nav>
          <div className="topbar-user">
            <span className="muted-inline">{merchant?.name}</span>
            <button className="secondary" onClick={logout}>
              Salir
            </button>
          </div>
        </div>
      </header>
      <main className="page">
        <Outlet />
      </main>
    </>
  )
}