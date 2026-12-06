import type { UseQueryResult } from '@tanstack/react-query'
import type { ReactNode } from 'react'

export function Skeleton({ height = 160 }: { height?: number }) {
  return <div className="skeleton" style={{ height }} aria-hidden="true" />
}

export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div className="state state--error" role="alert">
      <p>{message}</p>
      {onRetry && (
        <button className="btn btn--quiet" onClick={onRetry}>
          Спробувати ще раз
        </button>
      )}
    </div>
  )
}

export function EmptyState({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="state">
      <p className="state__title">{title}</p>
      {children && <p className="state__text">{children}</p>}
    </div>
  )
}

/** Показує скелетон, помилку з повтором або дані — щоб кожна секція завантажувалась незалежно. */
export function QueryBoundary<T>({
  query, height, children,
}: {
  query: UseQueryResult<T>
  height?: number
  children: (data: T) => ReactNode
}) {
  if (query.isPending) return <Skeleton height={height} />
  if (query.isError && !query.data)
    return <ErrorState message={query.error instanceof Error ? query.error.message : 'Не вдалося завантажити дані'} onRetry={() => query.refetch()} />
  return <>{children(query.data as T)}</>
}
