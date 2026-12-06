import { useEffect, useRef, useState, type FormEvent } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { activateAccount, forgotPassword, resendActivation, resetPassword } from '../api/account'
import { AuthShell } from '../components/AuthShell'

/** /activate?token=… — сторінка, на яку веде посилання з листа активації. */
export function ActivatePage() {
  const token = useSearchParams()[0].get('token') ?? ''
  const [state, setState] = useState<'working' | 'ok' | 'error'>(token ? 'working' : 'error')
  const [message, setMessage] = useState(token ? '' : 'У посиланні немає токена активації.')
  const started = useRef(false)

  useEffect(() => {
    if (!token || started.current) return
    started.current = true
    activateAccount(token)
      .then(() => setState('ok'))
      .catch((e: Error) => {
        setMessage(e.message)
        setState('error')
      })
  }, [token])

  const [email, setEmail] = useState('')
  const [resent, setResent] = useState(false)
  const [resendError, setResendError] = useState('')
  const resend = async (e: FormEvent) => {
    e.preventDefault()
    setResendError('')
    try {
      await resendActivation(email)
      setResent(true)
    } catch (err) {
      setResendError(err instanceof Error ? err.message : 'Не вдалося надіслати лист')
    }
  }

  return (
    <AuthShell title="Активація облікового запису" footer={<Link to="/login">Перейти до входу</Link>}>
      {state === 'working' && <p className="muted">Активуємо обліковий запис…</p>}
      {state === 'ok' && (
        <div className="form">
          <p className="notice notice--ok" role="status">Обліковий запис активовано. Тепер можна увійти.</p>
          <Link to="/login" className="btn btn--primary">Увійти</Link>
        </div>
      )}
      {state === 'error' && (
        <div className="form">
          <p className="form__error" role="alert">{message}</p>
          {resent ? (
            <p className="notice__done">Якщо обліковий запис існує й ще не активований, ми надіслали новий лист.</p>
          ) : (
            <form onSubmit={resend} className="form">
              <p className="muted small">Введіть e-mail, і ми надішлемо нове посилання.</p>
              <label className="field">
                <span>E-mail</span>
                <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="email" />
              </label>
              {resendError && <p className="form__error" role="alert">{resendError}</p>}
              <button className="btn btn--primary">Надіслати нове посилання</button>
            </form>
          )}
        </div>
      )}
    </AuthShell>
  )
}

/** /forgot-password — запит листа для відновлення пароля. */
export function ForgotPasswordPage() {
  const [email, setEmail] = useState('')
  const [pending, setPending] = useState(false)
  const [done, setDone] = useState<string | null>(null)
  const [error, setError] = useState('')

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    setError('')
    setPending(true)
    try {
      setDone((await forgotPassword(email)).message)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Не вдалося надіслати запит')
    } finally {
      setPending(false)
    }
  }

  return (
    <AuthShell title="Відновлення пароля" footer={<Link to="/login">Повернутися до входу</Link>}>
      {done ? (
        <div className="form">
          <p className="notice notice--ok" role="status">{done}</p>
          <p className="muted small">Посилання з листа діє обмежений час і спрацьовує лише один раз. Листа немає? Перевірте папку «Спам».</p>
        </div>
      ) : (
        <form onSubmit={submit} className="form">
          <p className="muted">Вкажіть e-mail облікового запису — ми надішлемо посилання для створення нового пароля.</p>
          <label className="field">
            <span>E-mail</span>
            <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="email" autoFocus />
          </label>
          {error && <p className="form__error" role="alert">{error}</p>}
          <button className="btn btn--primary" disabled={pending}>{pending ? 'Надсилаємо…' : 'Надіслати посилання'}</button>
        </form>
      )}
    </AuthShell>
  )
}

/** /reset-password?token=… — новий пароль за посиланням з листа. */
export function ResetPasswordPage() {
  const token = useSearchParams()[0].get('token') ?? ''
  const [password, setPassword] = useState('')
  const [repeat, setRepeat] = useState('')
  const [pending, setPending] = useState(false)
  const [error, setError] = useState(token ? '' : 'У посиланні немає токена відновлення.')
  const [done, setDone] = useState(false)
  const mismatch = repeat !== '' && password !== repeat

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    if (password !== repeat) return
    setError('')
    setPending(true)
    try {
      await resetPassword(token, password)
      setDone(true)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Не вдалося змінити пароль')
    } finally {
      setPending(false)
    }
  }

  if (done)
    return (
      <AuthShell title="Пароль змінено">
        <div className="form">
          <p className="notice notice--ok" role="status">Новий пароль збережено. Увійдіть із ним.</p>
          <Link to="/login" className="btn btn--primary">Увійти</Link>
        </div>
      </AuthShell>
    )

  return (
    <AuthShell title="Новий пароль" footer={<Link to="/login">Повернутися до входу</Link>}>
      <form onSubmit={submit} className="form">
        <label className="field">
          <span>Новий пароль</span>
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={8} autoComplete="new-password" autoFocus />
          <small>Не менше 8 символів</small>
        </label>
        <label className="field">
          <span>Повторіть пароль</span>
          <input type="password" value={repeat} onChange={(e) => setRepeat(e.target.value)} required autoComplete="new-password" aria-invalid={mismatch} />
          {mismatch && <small className="tone-del">Паролі не збігаються</small>}
        </label>
        {error && (
          <p className="form__error" role="alert">
            {error} <Link to="/forgot-password">Надіслати нове посилання</Link>
          </p>
        )}
        <button className="btn btn--primary" disabled={pending || !token || mismatch}>{pending ? 'Зберігаємо…' : 'Зберегти пароль'}</button>
      </form>
    </AuthShell>
  )
}
