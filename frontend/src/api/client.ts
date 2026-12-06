// Єдина точка звернень до REST API бекенду.
const BASE: string = import.meta.env.VITE_API_URL ?? '/api'

export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
  ) {
    super(message)
  }
}

type Params = Record<string, string | number | undefined | null>

let getToken: () => string | null = () => null
let onUnauthorized: () => void = () => {}

export function configureApi(opts: { getToken: () => string | null; onUnauthorized: () => void }) {
  getToken = opts.getToken
  onUnauthorized = opts.onUnauthorized
}

function query(params?: Params): string {
  const sp = new URLSearchParams()
  for (const [k, v] of Object.entries(params ?? {})) {
    if (v !== undefined && v !== null && v !== '') sp.set(k, String(v))
  }
  const s = sp.toString()
  return s ? `?${s}` : ''
}

async function toError(res: Response): Promise<ApiError> {
  let code = 'http_error'
  let message = `Помилка запиту (${res.status})`
  try {
    const data = await res.json()
    if (data?.error) {
      code = data.error.code ?? code
      message = data.error.message || message
    } else if (Array.isArray(data?.detail)) {
      // помилки валідації FastAPI
      code = 'validation_error'
      message =
        'Некоректні дані: ' +
        data.detail.map((d: { loc?: unknown[]; msg: string }) => `${d.loc?.slice(1).join('.') ?? ''} ${d.msg}`.trim()).join('; ')
    }
  } catch {
    /* тіло не JSON */
  }
  return new ApiError(res.status, code, message)
}

async function send(path: string, opts: { method?: string; body?: unknown; params?: Params; auth?: boolean }) {
  const { method = 'GET', body, params, auth = true } = opts
  const headers: Record<string, string> = {}
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  const token = getToken()
  if (auth && token) headers.Authorization = `Bearer ${token}`

  let res: Response
  try {
    res = await fetch(`${BASE}${path}${query(params)}`, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    })
  } catch {
    throw new ApiError(0, 'network', 'Сервер недоступний. Перевірте з’єднання та спробуйте ще раз.')
  }
  if (!res.ok) {
    if (res.status === 401 && auth) onUnauthorized()
    throw await toError(res)
  }
  return res
}

export async function api<T>(
  path: string,
  opts: { method?: string; body?: unknown; params?: Params; auth?: boolean } = {},
): Promise<T> {
  const res = await send(path, opts)
  if (res.status === 204) return undefined as T
  return (await res.json()) as T
}

/** Завантажує файл (PDF/CSV) із заголовком авторизації та віддає його браузеру як збереження. */
export async function downloadFile(path: string, params: Params, fallbackName: string): Promise<void> {
  const res = await send(path, { params })
  const blob = await res.blob()
  const match = /filename="?([^";]+)"?/.exec(res.headers.get('Content-Disposition') ?? '')
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = match?.[1] ?? fallbackName
  document.body.appendChild(a)
  a.click()
  a.remove()
  URL.revokeObjectURL(url)
}
