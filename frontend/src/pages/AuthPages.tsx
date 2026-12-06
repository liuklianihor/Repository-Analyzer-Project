import { useState, type FormEvent } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { resendActivation } from '../api/account'
import { ApiError } from '../api/client'
import { useCaptchaConfig } from '../api/hooks'
import { useAuth } from '../auth/AuthContext'
import { AuthShell } from '../components/AuthShell'
import { Captcha } from '../components/Captcha'

/** Кнопка «Надіслати лист ще раз» з підтвердженням після відправки. */
function ResendButton({ email }: { email: string }) {
  const [state, setState] = useState<'idle' | 'sending' | 'sent'>('idle')
  const [error, setError] = useState('')
  const send = async () => {
    setState('sending')
    setError('')
    try {
      await resendActivation(email)
      setState('sent')
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Не вдалося надіслати лист')
      setState('idle')
    }
  }
  if (state === 'sent') return <p className="notice__done">Лист надіслано повторно. Перевірте пошту (і папку «Спам»).</p>
  return (
    <>
      <button type="button" className="btn" onClick={send} disabled={state === 'sending'}>
        {state === 'sending' ? 'Надсилаємо…' : 'Надіслати лист ще раз'}
      </button>
      {error && <p className="form__error" role="alert">{error}</p>}
    </>
  )
}

export function LoginPage() {
  const { user, login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [pending, setPending] = useState(false)
  const [error, setError] = useState<{ code: string; message: string } | null>(null)
  if (user) return <Navigate to="/repositories" replace />

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    setError(null)
    setPending(true)
    try {
      await login(email, password)
      navigate((location.state as { from?: string } | null)?.from ?? '/repositories', { replace: true })
    } catch (err) {
      setError({
        code: err instanceof ApiError ? err.code : 'unknown',
        message: err instanceof Error ? err.message : 'Не вдалося увійти',
      })
    } finally {
      setPending(false)
    }
  }

  const locked = error?.code === 'too_many_attempts'
  return (
    <AuthShell title="Вхід" footer={<>Немає облікового запису? <Link to="/register">Зареєструватися</Link></>}>
      <form onSubmit={submit} className="form">
        <label className="field">
          <span>E-mail</span>
          <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" required autoFocus />
        </label>
        <label className="field">
          <span className="field__row">
            Пароль
            <Link to="/forgot-password" className="field__aside">Забули пароль?</Link>
          </span>
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" required />
        </label>

        {error?.code === 'email_not_verified' ? (
          <div className="notice notice--warn" role="alert">
            <p>{error.message}</p>
            <p className="notice__sub">Не отримали лист? Надішлемо новий — попереднє посилання тоді перестане діяти.</p>
            <ResendButton email={email} />
          </div>
        ) : error ? (
          <p className={locked ? 'notice notice--warn' : 'form__error'} role="alert">{error.message}</p>
        ) : null}

        <button className="btn btn--primary" disabled={pending}>{pending ? 'Входимо…' : 'Увійти'}</button>
        {locked && (
          <p className="muted small">Якщо ви забули пароль, його можна <Link to="/forgot-password">відновити через пошту</Link> — це також зніме блокування.</p>
        )}
      </form>
    </AuthShell>
  )
}

export function RegisterPage() {
  const { user, register } = useAuth()
  const captcha = useCaptchaConfig()
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [token, setToken] = useState<string | null>(null)
  const [captchaKey, setCaptchaKey] = useState(0)
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')
  const [sentTo, setSentTo] = useState<string | null>(null)
  if (user) return <Navigate to="/repositories" replace />

  const captchaOn = !!captcha.data?.enabled && !!captcha.data.site_key
  const waitingForCaptcha = captcha.isPending || (captchaOn && !token)

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    setError('')
    setPending(true)
    try {
      await register(name, email, password, token)
      setSentTo(email)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Не вдалося зареєструватися')
    } finally {
      setPending(false)
      // токен reCAPTCHA одноразовий: після будь-якої спроби віджет потрібно пройти знову
      setToken(null)
      setCaptchaKey((k) => k + 1)
    }
  }

  if (sentTo)
    return (
      <AuthShell title="Перевірте пошту" footer={<Link to="/login">Перейти до входу</Link>}>
        <div className="form">
          <p>
            Ми надіслали лист на <strong>{sentTo}</strong>. Перейдіть за посиланням у листі, щоб активувати обліковий
            запис. Посилання діє обмежений час і спрацьовує лише один раз.
          </p>
          <p className="muted small">Листа немає кілька хвилин? Перевірте папку «Спам» або надішліть його ще раз.</p>
          <div><ResendButton email={sentTo} /></div>
        </div>
      </AuthShell>
    )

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
          <small>На цю адресу прийде лист для активації облікового запису.</small>
        </label>
        <label className="field">
          <span>Пароль</span>
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="new-password" required minLength={8} />
          <small>Не менше 8 символів</small>
        </label>
        {captchaOn && <Captcha key={captchaKey} siteKey={captcha.data!.site_key!} onToken={setToken} />}
        {error && <p className="form__error" role="alert">{error}</p>}
        <button className="btn btn--primary" disabled={pending || waitingForCaptcha}>
          {pending ? 'Створюємо…' : 'Створити обліковий запис'}
        </button>
        {captchaOn && !token && <p className="muted small">Спершу підтвердіть, що ви не робот.</p>}
      </form>
    </AuthShell>
  )
}
