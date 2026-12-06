import { useEffect, useState } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { api, setToken, type User } from './api'
import { Layout } from './components/Layout'
import { ClaimDetailPage } from './pages/ClaimDetailPage'
import { ClaimsPage } from './pages/ClaimsPage'
import { DashboardPage } from './pages/DashboardPage'
import { ImportPage } from './pages/ImportPage'
import { LoginPage } from './pages/LoginPage'
import { WorkQueuePage } from './pages/WorkQueuePage'

export default function App() {
  const [user, setUser] = useState<User | null>(null)
  const [booting, setBooting] = useState(true)

  async function refreshUser() {
    try {
      const me = await api.me()
      setUser(me)
    } catch {
      setUser(null)
      setToken(null)
    } finally {
      setBooting(false)
    }
  }

  useEffect(() => {
    refreshUser()
  }, [])

  if (booting) {
    return (
      <div className="flex min-h-screen items-center justify-center text-[var(--muted)]">
        Starting Claims Desk…
      </div>
    )
  }

  if (!user) {
    return <LoginPage onSuccess={refreshUser} />
  }

  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout user={user} onLogout={() => { setToken(null); setUser(null) }} />}>
          <Route index element={<WorkQueuePage />} />
          <Route path="claims" element={<ClaimsPage />} />
          <Route path="claims/:id" element={<ClaimDetailPage />} />
          <Route path="dashboard" element={<DashboardPage />} />
          <Route path="import" element={<ImportPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}
