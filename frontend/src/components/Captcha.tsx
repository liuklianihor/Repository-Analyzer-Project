import { useEffect, useRef, useState } from 'react'

interface Grecaptcha {
  ready: (cb: () => void) => void
  render: (el: HTMLElement, opts: Record<string, unknown>) => number
}
declare global {
  interface Window {
    grecaptcha?: Grecaptcha
  }
}

const SCRIPT_URL = 'https://www.google.com/recaptcha/api.js?render=explicit&hl=uk'
let scriptPromise: Promise<void> | null = null

function loadScript(): Promise<void> {
  if (window.grecaptcha?.render) return Promise.resolve()
  scriptPromise ??= new Promise<void>((resolve, reject) => {
    const s = document.createElement('script')
    s.src = SCRIPT_URL
    s.async = true
    s.onload = () => resolve()
    s.onerror = () => {
      scriptPromise = null // дозволяємо повторну спробу
      s.remove()
      reject(new Error('script'))
    }
    document.head.appendChild(s)
  })
  return scriptPromise
}

/**
 * Віджет Google reCAPTCHA v2. Токен одноразовий: після кожної відправки форми батьківський компонент
 * змінює `key`, і віджет створюється наново.
 */
export function Captcha({ siteKey, onToken }: { siteKey: string; onToken: (token: string | null) => void }) {
  const box = useRef<HTMLDivElement>(null)
  const cb = useRef(onToken)
  cb.current = onToken
  const [failed, setFailed] = useState(false)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let cancelled = false
    setFailed(false)
    loadScript()
      .then(() => {
        window.grecaptcha?.ready(() => {
          if (cancelled || !box.current || box.current.childElementCount > 0) return
          window.grecaptcha!.render(box.current, {
            sitekey: siteKey,
            callback: (t: string) => cb.current(t),
            'expired-callback': () => cb.current(null),
            'error-callback': () => cb.current(null),
          })
        })
      })
      .catch(() => !cancelled && setFailed(true))
    return () => {
      cancelled = true
    }
  }, [siteKey, attempt])

  if (failed)
    return (
      <div className="notice notice--warn" role="alert">
        <p>Не вдалося завантажити перевірку «Я не робот». Вимкніть блокувальник реклами для цього сайту або перевірте з’єднання.</p>
        <button type="button" className="btn" onClick={() => setAttempt((n) => n + 1)}>Спробувати ще раз</button>
      </div>
    )
  return <div ref={box} className="captcha" aria-label="Перевірка «Я не робот»" />
}
