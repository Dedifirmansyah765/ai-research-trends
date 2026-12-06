import { useMemo, useState } from 'react'
import { useI18n, type Key } from '../../i18n'
import { useNode } from '../../hooks/useNode'
import { firebaseConfigured } from '../../services/firebase/client'
import { useCoverage } from '../../hooks/useCoverage'
import TrendsChart, { type Mode } from '../../components/charts/TrendsChart'
import type { YearlyStats } from '../../types'

type Row = { year: number; n: number; partial: boolean; diff: number | null; pct: number | null }
type SortKey = 'year' | 'n' | 'diff' | 'pct'
const MODES: Mode[] = ['line', 'area', 'bar']
const sel = 'rounded-md border border-slate-300 bg-white px-2 py-1.5 dark:border-slate-600 dark:bg-slate-800'

export default function Trends() {
  const { t, lang } = useI18n()
  const cov = useCoverage()
  const pn = { y: cov.partialYear ?? cov.year ?? '', m: cov.monthLong || '…' }
  const loc = lang === 'id' ? 'id-ID' : 'en-US'
  const { data, loading, error } = useNode<YearlyStats>('public/yearly_stats')
  const [mode, setMode] = useState<Mode>('area')
  const [from, setFrom] = useState<number | null>(null)
  const [to, setTo] = useState<number | null>(null)
  const [sort, setSort] = useState<{ k: SortKey; dir: 1 | -1 }>({ k: 'year', dir: -1 })
  const [cmp, setCmp] = useState<{ a: number | null; b: number | null }>({ a: null, b: null })

  const rows: Row[] = useMemo(() => {
    const e = Object.entries(data ?? {}).sort(([x], [y]) => +x - +y).map(([y, v]) => ({ year: +y, n: v.ai_articles, partial: !!v.partial }))
    return e.map((r, i) => {
      const p = i > 0 ? e[i - 1] : null, ok = p && !r.partial
      return { ...r, diff: ok ? r.n - p.n : null, pct: ok && p.n > 0 ? ((r.n - p.n) / p.n) * 100 : null }
    })
  }, [data])

  const years = rows.map((r) => r.year)
  const complete = rows.filter((r) => !r.partial)
  const lo = from ?? Math.max(years[0] ?? 0, 2010), hi = to ?? years[years.length - 1] ?? 0
  const visible = rows.filter((r) => r.year >= lo && r.year <= hi)
  const sorted = [...visible].sort((a, b) => {
    const x = a[sort.k], y = b[sort.k]
    return x == null ? 1 : y == null ? -1 : (x - y) * sort.dir
  })
  const peak = complete.reduce<Row | null>((m, r) => (!m || r.n > m.n ? r : m), null)
  const big = complete.reduce<Row | null>((m, r) => (r.diff != null && (!m || r.diff > (m.diff ?? 0)) ? r : m), null)
  const last = complete[complete.length - 1]
  const A = rows.find((r) => r.year === (cmp.a ?? 2022)), B = rows.find((r) => r.year === (cmp.b ?? last?.year))
  const n = (v: number) => v.toLocaleString(loc)
  const sgn = (v: number | null, d = 0) => (v == null ? '–' : `${v > 0 ? '+' : ''}${v.toLocaleString(loc, { maximumFractionDigits: d })}`)
  const status = !firebaseConfigured ? t('state.noconfig') : error ? t('state.error') : null
  const Opt = ({ v }: { v: number }) => <option value={v}>{v}</option>
  const Th = ({ k, label }: { k: SortKey; label: Key }) => (
    <th scope="col" aria-sort={sort.k === k ? (sort.dir === 1 ? 'ascending' : 'descending') : 'none'} className="py-2 pr-4 font-medium">
      <button onClick={() => setSort({ k, dir: sort.k === k ? (-sort.dir as 1 | -1) : -1 })} className="hover:underline">{t(label)}{sort.k === k ? (sort.dir === 1 ? ' ↑' : ' ↓') : ''}</button></th>)
  const Stat = ({ label, value, sub }: { label: string; value: string; sub?: string }) => (
    <div className="py-3 pr-6"><dd className="text-xl font-semibold tabular-nums">{value}</dd><dt className="text-sm text-slate2 dark:text-slate-400">{label}{sub ? ` · ${sub}` : ''}</dt></div>)

  return (
    <div className="mx-auto max-w-6xl px-5 py-8 sm:px-8 sm:py-10">
      <h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">{t('tr.title')}</h1>
      <p className="mt-2 max-w-2xl text-slate2 dark:text-slate-300">{t('tr.intro')}</p>
      {status && <p role="alert" className="mt-4">{status}</p>}
      {peak && big && last && (
        <dl className="mt-6 flex flex-wrap divide-x divide-slate-200 border-y border-slate-200 dark:divide-slate-700 dark:border-slate-700 [&>div+div]:pl-6">
          <Stat label={t('tr.peak')} value={String(peak.year)} sub={n(peak.n)} />
          <Stat label={t('tr.biggest')} value={String(big.year)} sub={sgn(big.diff)} />
          <Stat label={t('tr.latest', { y: last.year })} value={last.pct != null ? `${sgn(last.pct, 1)}%` : '–'} />
        </dl>)}
      <p className="mt-2 text-xs text-slate2 dark:text-slate-400">{t('tr.hlNote', pn)}</p>

      <div className="mt-8 flex flex-wrap items-center gap-3">
        <label className="text-sm">{t('tr.from')} <select className={sel} value={lo} onChange={(e) => setFrom(+e.target.value)}>{years.filter((y) => y <= hi).map((y) => <Opt key={y} v={y} />)}</select></label>
        <label className="text-sm">{t('tr.to')} <select className={sel} value={hi} onChange={(e) => setTo(+e.target.value)}>{years.filter((y) => y >= lo).map((y) => <Opt key={y} v={y} />)}</select></label>
        <div className="ml-auto flex gap-2" role="group" aria-label={t('tr.view')}>
          {MODES.map((m) => <button key={m} aria-pressed={mode === m} onClick={() => setMode(m)}
            className={`rounded-full border px-3 py-1 text-sm ${mode === m ? 'border-brand bg-brand text-white' : 'border-slate-300 dark:border-slate-600'}`}>{t(`tr.view.${m}` as Key)}</button>)}
        </div>
      </div>
      <div className="mt-4">{loading ? <div className="h-[340px] animate-pulse rounded-md bg-slate-200 dark:bg-slate-800" aria-busy="true" />
        : visible.length ? <TrendsChart data={visible.map((r) => ({ year: String(r.year), n: r.n, partial: r.partial }))} mode={mode}
          unit={t('growth.articles')} partialLabel={t('growth.partial', { m: cov.monthYear })} /> : <p className="text-slate2">{t('state.empty')}</p>}</div>
      {visible.some((r) => r.partial) && <p className="mt-2 text-sm text-slate2 dark:text-slate-400">{t('tr.partialNote', pn)}</p>}

      <section className="mt-10" aria-labelledby="cmp"><h2 id="cmp" className="text-xl font-semibold">{t('tr.compare')}</h2>
        <div className="mt-3 flex flex-wrap items-center gap-3">
          <select className={sel} aria-label="A" value={A?.year ?? ''} onChange={(e) => setCmp({ ...cmp, a: +e.target.value })}>{years.map((y) => <Opt key={y} v={y} />)}</select>
          <span>vs</span>
          <select className={sel} aria-label="B" value={B?.year ?? ''} onChange={(e) => setCmp({ ...cmp, b: +e.target.value })}>{years.map((y) => <Opt key={y} v={y} />)}</select>
        </div>
        {A && B && (<p className="mt-3 tabular-nums">{A.year}: {n(A.n)} → {B.year}: {n(B.n)} · {t('tr.diff')} {sgn(B.n - A.n)}{A.n > 0 ? ` · ×${(B.n / A.n).toLocaleString(loc, { maximumFractionDigits: 1 })}` : ''}{(A.partial || B.partial) ? ` · ${t('tr.cmpPartial')}` : ''}</p>)}
      </section>

      <section className="mt-10" aria-labelledby="tbl"><h2 id="tbl" className="text-xl font-semibold">{t('tr.table')}</h2>
        <div className="mt-3 max-h-[28rem] overflow-auto"><table className="w-full min-w-[30rem] text-left text-sm">
          <thead className="sticky top-0 border-b border-slate-300 bg-mist dark:border-slate-600 dark:bg-navy"><tr><Th k="year" label="tr.col.year" /><Th k="n" label="tr.col.articles" /><Th k="diff" label="tr.col.change" /><Th k="pct" label="tr.col.growth" /></tr></thead>
          <tbody className="divide-y divide-slate-200 tabular-nums dark:divide-slate-700">{sorted.map((r) => (
            <tr key={r.year}><td className="py-2 pr-4">{r.year}{r.partial ? ' *' : ''}</td><td className="pr-4">{n(r.n)}</td><td className="pr-4">{sgn(r.diff)}</td><td>{r.pct != null ? `${sgn(r.pct, 1)}%` : '–'}</td></tr>))}</tbody></table></div>
        <p className="mt-2 text-xs text-slate2 dark:text-slate-400">* {t('tr.partialNote', pn)}</p>
      </section>
    </div>
  )
}
