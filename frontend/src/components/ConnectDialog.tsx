import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { useConnectRepository } from '../api/hooks'
import { Modal } from './Modal'
import { useToast } from './Toast'

export function ConnectDialog({ open, onClose }: { open: boolean; onClose: () => void }) {
  const [url, setUrl] = useState('')
  const [token, setToken] = useState('')
  const connect = useConnectRepository()
  const navigate = useNavigate()
  const toast = useToast()

  const close = () => {
    setUrl('')
    setToken('')
    connect.reset()
    onClose()
  }

  const submit = (e: FormEvent) => {
    e.preventDefault()
    connect.mutate(
      { url: url.trim(), token: token.trim() || undefined },
      {
        onSuccess: (res) => {
          toast('Репозиторій підключено. Завантажуємо дані з GitHub…')
          close()
          navigate(`/repositories/${res.repository.id}`)
        },
      },
    )
  }

  return (
    <Modal open={open} onClose={close} title="Підключити репозиторій">
      <form onSubmit={submit} className="form">
        <label className="field">
          <span>Посилання на репозиторій</span>
          <input
            value={url} onChange={(e) => setUrl(e.target.value)} required autoFocus
            placeholder="https://github.com/власник/репозиторій" inputMode="url"
          />
        </label>
        <label className="field">
          <span>Personal Access Token (необов’язково)</span>
          <input type="password" value={token} onChange={(e) => setToken(e.target.value)} autoComplete="off" placeholder="ghp_…" />
          <small>
            Потрібен лише для приватних репозиторіїв і дає вищий ліміт запитів. Достатньо прав на читання; токен
            зберігається в зашифрованому вигляді.
          </small>
        </label>
        {connect.isError && <p className="form__error" role="alert">{connect.error.message}</p>}
        <div className="modal__actions">
          <button type="button" className="btn btn--quiet" onClick={close}>Скасувати</button>
          <button className="btn btn--primary" disabled={connect.isPending}>{connect.isPending ? 'Підключаємо…' : 'Підключити'}</button>
        </div>
      </form>
    </Modal>
  )
}
