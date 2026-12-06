import { useChangeRole, useChangeStatus, useUsers } from '../api/hooks'
import type { Role } from '../api/types'
import { useAuth } from '../auth/AuthContext'
import { ROLE_LABEL } from '../components/Layout'
import { QueryBoundary } from '../components/QueryBoundary'
import { useToast } from '../components/Toast'
import { fmtDay } from '../libr/format'

export function UsersPage() {
  const { user: me } = useAuth()
  const users = useUsers()
  const changeRole = useChangeRole()
  const changeStatus = useChangeStatus()
  const toast = useToast()

  return (
    <>
      <div className="pagehead">
        <div>
          <h1>Користувачі</h1>
          <p className="muted">Керування ролями та доступом до системи.</p>
        </div>
      </div>
      <QueryBoundary query={users} height={200}>
        {(list) => (
          <div className="tablewrap sheet">
            <table className="table">
              <thead>
                <tr>
                  <th scope="col">Користувач</th>
                  <th scope="col">Роль</th>
                  <th scope="col">Зареєстрований</th>
                  <th scope="col">Доступ</th>
                </tr>
              </thead>
              <tbody>
                {list.map((u) => {
                  const self = u.id === me?.id
                  return (
                    <tr key={u.id} className={u.is_active ? '' : 'row--off'}>
                      <th scope="row">
                        {u.name}{self && <span className="chip">це ви</span>}{!u.email_verified && <span className="chip chip--warn">e-mail не підтверджено</span>}
                        <div className="muted small">{u.email}</div>
                      </th>
                      <td>
                        <select
                          aria-label={`Роль користувача ${u.name}`}
                          value={u.role}
                          disabled={self || changeRole.isPending}
                          onChange={(e) => changeRole.mutate({ id: u.id, role: e.target.value as Role }, {
                            onSuccess: () => toast('Роль змінено'),
                            onError: (err) => toast(err.message, 'error'),
                          })}
                        >
                          {(Object.keys(ROLE_LABEL) as Role[]).map((r) => <option key={r} value={r}>{ROLE_LABEL[r]}</option>)}
                        </select>
                      </td>
                      <td className="nowrap">{fmtDay(u.created_at.slice(0, 10))}</td>
                      <td>
                        <button
                          className={`btn ${u.is_active ? 'btn--quiet' : ''}`}
                          disabled={self || changeStatus.isPending}
                          onClick={() => changeStatus.mutate({ id: u.id, is_active: !u.is_active }, {
                            onSuccess: () => toast(u.is_active ? 'Обліковий запис вимкнено' : 'Обліковий запис увімкнено'),
                            onError: (err) => toast(err.message, 'error'),
                          })}
                        >
                          {u.is_active ? 'Вимкнути' : 'Увімкнути'}
                        </button>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </QueryBoundary>
    </>
  )
}
