import { useState, type FormEvent, type ReactNode } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import { BrandMark } from '../components/BrandMark'
import { LaneArt } from '../components/LaneArt'

function AuthShell({ title, children, footer }: { title: string; children: ReactNode; footer: ReactNode }) {
  return (
    <div className="auth">
      <aside className="auth__art">
        <div className="auth__brand">
          <BrandMark size={32} />
          <span>Repository Analyzer</span>
        </div>
        <LaneArt />
        <p className="auth__claim">Хто, коли і скільки зробив у репозиторії — без ручного аналізу git log.</p>
      </aside>
      <main className="auth__form">
        <div className="auth__card">
          <h1>{title}</h1>
          {children}
          <p className="auth__footer">{footer}</p>
        </div>
      </main>
    </div>
  )
}

function useAuthForm(action: () => Promise<void>) {
  const [error, setError] = useState('')
  const [pending, setPending] = useState(false)
  const navigate = useNavigate()
  const location = useLocation()
  const submit = async (e: FormEvent) => {
    e.preventDefault()
    setError('')
    setPending(true)
    try {
      await action()
      navigate((location.state as { from?: string } | null)?.from ?? '/repositories', { replace: true })
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Не вдалося виконати дію')
    } finally {
      setPending(false)
    }
  }
  return { error, pending, submit }
}

export function LoginPage() {
  const { user, login } = useAuth()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const { error, pending, submit } = useAuthForm(() => login(email, password))
  if (user) return <Navigate to="/repositories" replace />
  return (
    <AuthShell title="Вхід" footer={<>Немає облікового запису? <Link to="/register">Зареєструватися</Link></>}>
      <form onSubmit={submit} className="form">
        <label className="field">
          <span>E-mail</span>
          <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" required autoFocus />
        </label>
        <label className="field">
          <span>Пароль</span>
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" required />
        </label>
        {error && <p className="form__error" role="alert">{error}</p>}
        <button className="btn btn--primary" disabled={pending}>{pending ? 'Входимо…' : 'Увійти'}</button>
      </form>
    </AuthShell>
  )
}

export function RegisterPage() {
  const { user, register } = useAuth()
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const { error, pending, submit } = useAuthForm(() => register(name, email, password))
  if (user) return <Navigate to="/repositories" replace />
  return (
    <AuthShell title="Реєстрація" footer={<>Уже є обліковий запис? <Link to="/login">Увійти</Link></>}>
      <form onSubmit={submit} className="form">
        <label className="field">
          <span>Ім’я</span>
          <input value={name} onChange={(e) => setName(e.target.value)} autoComplete="name" required maxLength={100} autoFocus />
        </label>
        <label className="field">
          <span>E-mail</span>
          <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" required />
        </label>
        <label className="field">
          <span>Пароль</span>
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="new-password" required minLength={8} />
          <small>Не менше 8 символів</small>
        </label>
        {error && <p className="form__error" role="alert">{error}</p>}
        <button className="btn btn--primary" disabled={pending}>{pending ? 'Створюємо…' : 'Створити обліковий запис'}</button>
      </form>
    </AuthShell>
  )
}
