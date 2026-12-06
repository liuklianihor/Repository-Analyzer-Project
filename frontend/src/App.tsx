import { Navigate, Route, Routes } from 'react-router-dom'
import { RequireAuth, RequireRole } from './auth/guards'
import { Layout } from './components/Layout'
import { ActivatePage, ForgotPasswordPage, ResetPasswordPage } from './pages/AccountPages'
import { ComparePage } from './pages/ComparePage'
import { DashboardPage } from './pages/DashboardPage'
import { HistoryPage } from './pages/HistoryPage'
import { LoginPage, RegisterPage } from './pages/AuthPages'
import { RepositoriesPage } from './pages/RepositoriesPage'
import { UsersPage } from './pages/UsersPage'

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route path="/activate" element={<ActivatePage />} />
      <Route path="/forgot-password" element={<ForgotPasswordPage />} />
      <Route path="/reset-password" element={<ResetPasswordPage />} />
      <Route element={<RequireAuth />}>
        <Route element={<Layout />}>
          <Route path="/repositories" element={<RepositoriesPage />} />
          <Route path="/repositories/:id" element={<DashboardPage />} />
          <Route element={<RequireRole roles={['ADMIN', 'MANAGER']} />}>
            <Route path="/repositories/:id/compare" element={<ComparePage />} />
          </Route>
          <Route path="/history" element={<HistoryPage />} />
          <Route element={<RequireRole roles={['ADMIN']} />}>
            <Route path="/users" element={<UsersPage />} />
          </Route>
        </Route>
      </Route>
      <Route path="*" element={<Navigate to="/repositories" replace />} />
    </Routes>
  )
}
