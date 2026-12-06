import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useDeleteRepository, useRepositories } from '../api/hooks'
import type { Repository } from '../api/types'
import { ConnectDialog } from '../components/ConnectDialog'
import { Modal } from '../components/Modal'
import { EmptyState, QueryBoundary } from '../components/QueryBoundary'
import { useToast } from '../components/Toast'
import { fmtRelative } from '../libr/format'

export function RepositoriesPage() {
  const repos = useRepositories()
  const del = useDeleteRepository()
  const toast = useToast()
  const [connectOpen, setConnectOpen] = useState(false)
  const [toDelete, setToDelete] = useState<Repository | null>(null)

  return (
    <>
      <div className="pagehead">
        <div>
          <h1>Репозиторії</h1>
          <p className="muted">Підключені репозиторії, до яких у вас є доступ.</p>
        </div>
        <button className="btn btn--primary" onClick={() => setConnectOpen(true)}>Підключити репозиторій</button>
      </div>

      <QueryBoundary query={repos} height={180}>
        {(list) =>
          list.length === 0 ? (
            <EmptyState title="Ще немає жодного репозиторію">
              Підключіть репозиторій за посиланням на GitHub — дані завантажаться автоматично, і ви побачите статистику команди.
            </EmptyState>
          ) : (
            <ul className="repolist">
              {list.map((r) => (
                <li key={r.id} className="repo">
                  <div className="repo__main">
                    <Link to={`/repositories/${r.id}`} className="repo__name">
                      <span className="repo__owner">{r.owner}/</span>{r.name}
                    </Link>
                    <div className="repo__meta">
                      {r.is_private && <span className="chip">Приватний</span>}
                      <span>Основна гілка: {r.default_branch}</span>
                      <span>{r.last_synced_at ? `Дані оновлено ${fmtRelative(r.last_synced_at)}` : 'Дані ще не завантажені'}</span>
                    </div>
                  </div>
                  <div className="repo__actions">
                    <Link to={`/repositories/${r.id}`} className="btn">Відкрити</Link>
                    <button className="btn btn--quiet" onClick={() => setToDelete(r)}>Видалити</button>
                  </div>
                </li>
              ))}
            </ul>
          )
        }
      </QueryBoundary>

      <ConnectDialog open={connectOpen} onClose={() => setConnectOpen(false)} />

      <Modal open={!!toDelete} onClose={() => setToDelete(null)} title="Видалити зі списку?">
        <p>
          Репозиторій <strong>{toDelete?.owner}/{toDelete?.name}</strong> зникне з вашого списку. Самі дані на GitHub не
          змінюються.
        </p>
        <div className="modal__actions">
          <button className="btn btn--quiet" onClick={() => setToDelete(null)}>Скасувати</button>
          <button
            className="btn btn--danger"
            disabled={del.isPending}
            onClick={() =>
              toDelete &&
              del.mutate(toDelete.id, {
                onSuccess: () => { toast('Репозиторій видалено зі списку'); setToDelete(null) },
                onError: (e) => toast(e.message, 'error'),
              })
            }
          >
            Видалити
          </button>
        </div>
      </Modal>
    </>
  )
}
