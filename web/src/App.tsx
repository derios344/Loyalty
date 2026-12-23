import type { ReactNode } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'
import { useAuth } from './auth'
import Layout from './Layout'
import CustomerDetail from './pages/CustomerDetail'
import Customers from './pages/Customers'
import Login from './pages/Login'
import Rewards from './pages/Rewards'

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
        element={
          <Protected>
            <Layout />
          </Protected>
        }
      >
        <Route path="/" element={<Navigate to="/customers" replace />} />
        <Route path="/customers" element={<Customers />} />
        <Route path="/customers/:id" element={<CustomerDetail />} />
        <Route path="/rewards" element={<Rewards />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}