import type { ReactNode } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'
import { useAuth } from './auth'
import Home from './pages/Home'
import Login from './pages/Login'

function Protected({ children }: { children: ReactNode }) {
  const { merchant, loading } = useAuth()
  if (loading) return <p className="muted center">Cargando…</p>
  return merchant ? <>{children}</> : <Navigate to="/login" replace />
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route
        path="/"
        element={
          <Protected>
            <Home />
          </Protected>
        }
      />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}