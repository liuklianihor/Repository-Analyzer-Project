import { isJobActive } from '../api/hooks'
import type { SyncStatusResponse } from '../api/types'
import { fmtNum, fmtTime } from '../libr/format'

/** Прогрес завантаження, ліміт GitHub API та помилки синхронізації. */
export function SyncBanner({ status, onRetry, retrying }: { status: SyncStatusResponse | undefined; onRetry: () => void; retrying: boolean }) {
  const job = status?.job
  if (!job) return null

  if (isJobActive(job) && job.status === 'WAITING_RATE_LIMIT') {
    return (
      <div className="banner banner--warn" role="status">
        <span>
          <strong>Досягнуто ліміт запитів GitHub.</strong>{' '}
          Завантаження продовжиться автоматично{job.rate_limit_reset_at && <> приблизно о {fmtTime(job.rate_limit_reset_at)}</>}.
          {' '}Уже завантажено: {fmtNum(job.items_loaded)}.
        </span>
      </div>
    )
  }
  if (isJobActive(job)) {
    return (
      <div className="banner banner--info" role="status">
        <span className="spinner" aria-hidden="true" />
        <span>
          <strong>Завантажуємо дані з GitHub…</strong> Завантажено записів: {fmtNum(job.items_loaded)}. Графіки оновлюються по ходу завантаження.
        </span>
      </div>
    )
  }
  if (job.status === 'FAILED') {
    return (
      <div className="banner banner--error" role="alert">
        <span>
          <strong>Не вдалося оновити дані.</strong> {job.error_message ?? 'Невідома помилка.'}
          {job.rate_limit_reset_at && <> Спробуйте після {fmtTime(job.rate_limit_reset_at)}.</>}
        </span>
        <button className="btn" onClick={onRetry} disabled={retrying}>Повторити</button>
      </div>
    )
  }
  return null
}
