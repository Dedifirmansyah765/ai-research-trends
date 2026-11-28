import { useDeferredValue, useMemo, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { useI18n, type Key } from '../../i18n'
import { useNode } from '../../hooks/useNode'
import { firebaseConfigured } from '../../services/firebase/client'
import { MomentumChip, Spark, topicName } from '../../components/topics/parts'
import type { TopicIndexItem } from '../../types'

const PAGE = 24
const FILTERS = ['all', 'increasing', 'stable', 'decreasing', 'insufficient_data'] as const
const SORTS = ['largest', 'smallest', 'growthHigh', 'growthLow', 'az'] as const
const RANKED = ['increasing', 'stable', 'decreasing']
const FKEY: Record<(typeof FILTERS)[number], Key> = { all: 'topics.f.all', increasing: 'mom.increasing', stable: 'mom.stable', decreasing: 'mom.decreasing', insufficient_data: 'mom.insufficient' }

export default function TopicExplorer() {
  const { t, lang } = useI18n()
  const [sp, setSp] = useSearchParams()
  const q = sp.get('q') ?? ''
  const dq = useDeferredValue(q).trim().toLowerCase()
  const [filter, setFilter] = useState<(typeof FILTERS)[number]>('all')
  const [sort, setSort] = useState<(typeof SORTS)[number]>('largest')
  const [page, setPage] = useState(0)
  const { data, loading, error } = useNode<Record<string, TopicIndexItem>>('public/topic_index')

  const items = useMemo(() => Object.values(data ?? {}).map((x) => ({ ...x, name: topicName(x, lang) })), [data, lang])
  const rows = useMemo(() => {
    const g = (x: TopicIndexItem) => (RANKED.includes(x.momentum) && x.share_change_pp != null ? x.share_change_pp : null)
    const list = items.filter((x) => (filter === 'all' || x.momentum === filter) &&
      (!dq || `${x.id} ${x.label} ${x.name} ${(x.keywords ?? []).join(' ')}`.toLowerCase().includes(dq)))
    const cmpNull = (a: number | null, b: number | null, dir: 1 | -1) => a == null ? (b == null ? 0 : 1) : b == null ? -1 : (a - b) * dir
    return list.sort((a, b) => sort === 'largest' ? b.total - a.total : sort === 'smallest' ? a.total - b.total
      : sort === 'growthHigh' ? cmpNull(g(a), g(b), -1) : sort === 'growthLow' ? cmpNull(g(a), g(b), 1) : a.name.localeCompare(b.name))
  }, [items, dq, filter, sort])

  const pages = Math.max(1, Math.ceil(rows.length / PAGE))
  const cur = Math.min(page, pages - 1)
  const status = !firebaseConfigured ? t('state.noconfig') : error ? t('state.error') : null

  return (
    <div className="mx-auto max-w-6xl px-5 py-8 sm:px-8 sm:py-10">
      <h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">{t('topics.title')}</h1>
      <p className="mt-2 max-w-2xl text-slate2 dark:text-slate-300">{t('topics.intro')}</p>
      <div className="mt-6 flex flex-wrap items-center gap-3">
        <input value={q} onChange={(e) => { setSp(e.target.value ? { q: e.target.value } : {}, { replace: true }); setPage(0) }}
          placeholder={t('search.placeholder')} aria-label={t('search.placeholder')}
          className="min-w-[14rem] flex-1 rounded-md border border-slate-300 bg-white px-3 py-2 dark:border-slate-600 dark:bg-slate-800" />
        <select value={sort} onChange={(e) => { setSort(e.target.value as (typeof SORTS)[number]); setPage(0) }} aria-label={t('topics.sort')}
          className="rounded-md border border-slate-300 bg-white px-3 py-2 dark:border-slate-600 dark:bg-slate-800">
          {SORTS.map((s) => <option key={s} value={s}>{t(`sort.${s}` as Key)}</option>)}
        </select>
      </div>
      <div className="mt-3 flex flex-wrap gap-2" role="group" aria-label="Momentum">
        {FILTERS.map((f) => (
          <button key={f} onClick={() => { setFilter(f); setPage(0) }} aria-pressed={filter === f}
            className={`rounded-full border px-3 py-1 text-sm ${filter === f ? 'border-brand bg-brand text-white' : 'border-slate-300 hover:bg-white dark:border-slate-600 dark:hover:bg-slate-800'}`}>{t(FKEY[f])}</button>
        ))}
      </div>
      <p className="mt-4 text-sm text-slate2 dark:text-slate-400" aria-live="polite">{loading ? t('state.loading') : t('topics.count', { n: rows.length })}</p>
      {status && <p role="alert" className="mt-3 rounded-md border border-amber-300 bg-amber-50 p-4 text-amber-900 dark:border-amber-700 dark:bg-amber-950 dark:text-amber-200">{status}</p>}
      {!loading && !status && rows.length === 0 && <p className="mt-6 text-slate2">{t('topics.none')}</p>}
      <ul className="mt-2 divide-y divide-slate-200 border-y border-slate-200 dark:divide-slate-700 dark:border-slate-700">
        {rows.slice(cur * PAGE, cur * PAGE + PAGE).map((x) => (
          <li key={x.id}>
            <Link to={`/topics/${x.id}`} className="grid gap-x-4 gap-y-1 px-1 py-3 hover:bg-white dark:hover:bg-slate-800/60 sm:grid-cols-[minmax(0,1fr)_7rem_9rem_6rem] sm:items-center">
              <div className="min-w-0">
                <div className="font-medium">{x.name} <span className="ml-1 text-xs font-normal text-slate2">{x.id}</span></div>
                <div className="truncate text-sm text-slate2 dark:text-slate-400">{(x.keywords ?? []).join(', ')}</div>
              </div>
              <div className="text-sm tabular-nums">{x.total.toLocaleString(lang === 'id' ? 'id-ID' : 'en-US')} <span className="text-slate2">{t('growth.articles')}</span></div>
              <MomentumChip m={x.momentum} />
              <Spark values={x.spark} />
            </Link>
          </li>
        ))}
      </ul>
      {pages > 1 && (
        <div className="mt-5 flex items-center justify-between text-sm">
          <button disabled={cur === 0} onClick={() => setPage(cur - 1)} className="rounded-md border border-slate-300 px-3 py-1.5 disabled:opacity-40 dark:border-slate-600">{t('topics.prev')}</button>
          <span>{t('topics.page', { p: cur + 1, n: pages })}</span>
          <button disabled={cur >= pages - 1} onClick={() => setPage(cur + 1)} className="rounded-md border border-slate-300 px-3 py-1.5 disabled:opacity-40 dark:border-slate-600">{t('topics.next')}</button>
        </div>
      )}
    </div>
  )
}
