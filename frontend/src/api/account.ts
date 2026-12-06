// Сценарії облікового запису, що не потребують входу: активація, повторний лист, відновлення пароля.
import { api } from './client'
import type { Message } from './types'

const post = <T>(path: string, body: unknown) => api<T>(path, { method: 'POST', body, auth: false })

export const activateAccount = (token: string) => post<Message>('/auth/activate', { token })
export const resendActivation = (email: string) => post<Message>('/auth/resend-activation', { email })
export const forgotPassword = (email: string) => post<Message>('/auth/forgot-password', { email })
export const resetPassword = (token: string, password: string) => post<Message>('/auth/reset-password', { token, password })
