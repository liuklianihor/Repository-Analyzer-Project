import { useCallback, useMemo } from 'react'
import { useSearchParams } from 'react-router-dom'
import type { Filters, GroupBy } from '../api/types'

const GROUPS: GroupBy[] = ['day', 'week', 'month']

export function useFilters() {
  const [sp, setSp] = useSearchParams()
  const filters = useMemo<Filters>(
    () => ({
      from: sp.get('from') || undefined,
      to: sp.get('to') || undefined,
      branch: sp.get('branch') || undefined,
      contributor: sp.get('contributor') || undefined,
    }),
    [sp],
  )
  const rawGroup = sp.get('group') as GroupBy | null
  const group = rawGroup && GROUPS.includes(rawGroup) ? rawGroup : undefined

  const update = useCallback(
    (patch: Record<string, string | undefined>) =>
      setSp(
        (prev) => {
          const next = new URLSearchParams(prev)
          for (const [k, v] of Object.entries(patch)) {
            if (v) next.set(k, v)
            else next.delete(k)
          }
          return next
        },
        { replace: true },
      ),
    [setSp],
  )
  const reset = useCallback(() => update({ from: undefined, to: undefined, branch: undefined, contributor: undefined }), [update])
  const active = !!(filters.from || filters.to || filters.branch || filters.contributor)
  return { filters, group, update, reset, active }
}
