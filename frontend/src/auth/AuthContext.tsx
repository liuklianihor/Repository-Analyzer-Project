import { useQueryClient } from '@tanstack/react-query'
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { api, configureApi } from '../api/client'
import type { Role, TokenResponse, User } from '../api/types'

const STORAGE_KEY = 'ra.token'

interface AuthState {
  user: User | null
  loading: boolean
  login: (email: string, password: string) => Promise<void>
  register: (name: string, email: string, password: string, captchaToken: string | null) => Promise<void>
  logout: () => void
  hasRole: (...roles: Role[]) => boolean
}

const AuthContext = createContext<AuthState | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const qc = useQueryClient()
  const tokenRef = useRef<string | null>(localStorage.getItem(STORAGE_KEY))
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(!!tokenRef.current)

  const logout = useCallback(() => {
    tokenRef.current = null
    localStorage.removeItem(STORAGE_KEY)
    setUser(null)
    qc.clear()
  }, [qc])

  // Налаштовуємо API-клієнт до першого запиту
  configureApi({ getToken: () => tokenRef.current, onUnauthorized: logout })

  useEffect(() => {
    if (!tokenRef.current) return
    api<User>('/auth/me')
      .then(setUser)
      .catch(() => logout())
      .finally(() => setLoading(false))
  }, [logout])

  const login = useCallback(async (email: string, password: string) => {
    const res = await api<TokenResponse>('/auth/login', { method: 'POST', body: { email, password }, auth: false })
    tokenRef.current = res.access_token
    localStorage.setItem(STORAGE_KEY, res.access_token)
    setUser(res.user)
  }, [])

  // Після реєстрації вхід недоступний, доки e-mail не підтверджено, тому автоматичного логіну немає.
  const register = useCallback(async (name: string, email: string, password: string, captchaToken: string | null) => {
    await api('/auth/register', {
      method: 'POST',
      body: { name, email, password, captcha_token: captchaToken },
      auth: false,
    })
  }, [])

  const value = useMemo<AuthState>(
    () => ({ user, loading, login, register, logout, hasRole: (...roles) => !!user && roles.includes(user.role) }),
    [user, loading, login, register, logout],
  )
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider')
  return ctx
}
