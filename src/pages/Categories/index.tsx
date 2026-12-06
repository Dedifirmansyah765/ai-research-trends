import { useMemo, useState } from 'react'
import { useI18n } from '../../i18n'
import { useNode } from '../../hooks/useNode'
import { firebaseConfigured } from '../../services/firebase/client'
import CategoriesChart from '../../components/charts/CategoriesChart'
import { TXT } from '../About/content'
import { useCoverage } from '../../hooks/useCoverage'

type Stats = Record<string, Record<string, number>>
const KEYS = ['cs_AI', 'cs_LG', 'cs_CL', 'cs_CV', 'stat_ML']
const sel = 'rounded-md border border-slate-300 bg-white px-2 py-1.5 dark:border-slate-600 dark:bg-slate-800'

export default function Categories() {
  const { t, lang } = useI18n()
  const cov = useCoverage()
  const loc = lang === 'id' ? 'id-ID' : 'en-US'
  const { data, loading, error } = useNode<Stats>('public/category_stats')
  const [from, setFrom] = useState(2010)
  const [percent, setPercent] = useState(false)
  const desc = Object.fromEntries(TXT[lang].catList.map(([c, d]) => [c.replace('.', '_'), d]))

  const years = useMemo(() => Object.keys(data ?? {}).sort(), [data])
  const totals = useMemo(() => {
    const all = years.reduce((s, y) => s + (data?.[y]?.total ?? 0), 0)
    const lastFull = [...years].reverse().find((y) => y !== String(cov.partialYear))
    return KEYS.map((k) => {
      const n = years.reduce((s, y) => s + (data?.[y]?.[k] ?? 0), 0)
      return { k, label: k.replace('_', '.'), n, share: all ? (n / all) * 100 : 0, latest: lastFull ? data?.[lastFull]?.[k] ?? 0 : 0, lastFull }
    }).sort((a, b) => b.n - a.n)
  }, [data, years, cov.partialYear])
  const shown = years.filter((y) => +y >= from)
  const series = KEYS.map((k) => ({ name: k.replace('_', '.'), values: shown.map((y) => { const v = data?.[y]?.[k] ?? 0, tot = data?.[y]?.total ?? 0; return percent ? (tot ? (v / tot) * 100 : 0) : v }) }))
  const status = !firebaseConfigured ? t('state.noconfig') : error ? t('state.error') : null
  const n = (v: number) => v.toLocaleString(loc)

  return (
    <div className="mx-auto max-w-6xl px-5 py-8 sm:px-8 sm:py-10">
      <h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">{t('cat.title')}</h1>
      <p className="mt-2 max-w-3xl text-slate2 dark:text-slate-300">{t('cat.intro')}</p>
      <p className="mt-2 max-w-3xl text-sm text-slate2 dark:text-slate-400">{t('cat.overlap')}</p>
      {status ? <p role="alert" className="mt-6">{status}</p> : loading ? <div className="mt-6 h-64 animate-pulse rounded-md bg-slate-200 dark:bg-slate-800" aria-busy="true" />
        : years.length === 0 ? <p className="mt-6 text-slate2">{t('cat.none')}</p> : (<>
          <section className="mt-8" aria-labelledby="c1"><h2 id="c1" className="text-xl font-semibold">{t('cat.dist', { a: cov.start ?? '', b: cov.year ?? '' })}</h2>
            <ul className="mt-3 divide-y divide-slate-200 border-y border-slate-200 dark:divide-slate-700 dark:border-slate-700">
              {totals.map((c) => (
                <li key={c.k} className="grid gap-x-6 gap-y-1 py-3 sm:grid-cols-[6rem_1fr_14rem] sm:items-center">
                  <div className="font-medium">{c.label}</div>
                  <div><div className="text-sm text-slate2 dark:text-slate-300">{desc[c.k]}</div>
                    <div className="mt-2 h-2 rounded-sm bg-slate-200 dark:bg-slate-700"><div className="h-2 rounded-sm bg-brand" style={{ width: `${c.share}%` }} aria-hidden /></div></div>
                  <div className="text-sm tabular-nums sm:text-right"><b>{n(c.n)}</b> {t('growth.articles')} · {c.share.toFixed(1)}%</div>
                </li>))}
            </ul></section>

          <section className="mt-10" aria-labelledby="c2"><h2 id="c2" className="text-xl font-semibold">{t('cat.evo')}</h2>
            <div className="mt-3 flex flex-wrap items-center gap-3">
              <label className="text-sm">{t('tr.from')} <select className={sel} value={from} onChange={(e) => setFrom(+e.target.value)}>{years.filter((y) => +y < (cov.partialYear ?? 9999)).map((y) => <option key={y} value={y}>{y}</option>)}</select></label>
              <div className="ml-auto flex gap-2" role="group" aria-label={t('tr.view')}>
                {[false, true].map((p) => <button key={String(p)} aria-pressed={percent === p} onClick={() => setPercent(p)}
                  className={`rounded-full border px-3 py-1 text-sm ${percent === p ? 'border-brand bg-brand text-white' : 'border-slate-300 dark:border-slate-600'}`}>{t(p ? 'cat.mode.share' : 'cat.mode.count')}</button>)}</div></div>
            <div className="mt-3"><CategoriesChart years={shown} series={series} percent={percent} /></div>
            {cov.partialYear && <p className="mt-2 text-sm text-slate2 dark:text-slate-400">{t('tr.partialNote', { y: cov.partialYear, m: cov.monthLong })}</p>}
            <p className="mt-2 max-w-3xl text-sm text-slate2 dark:text-slate-400">{t('cat.note')}</p></section>

          <section className="mt-10" aria-labelledby="c3"><h2 id="c3" className="text-xl font-semibold">{t('cat.table')}</h2>
            <div className="mt-3 overflow-x-auto"><table className="w-full min-w-[30rem] text-left text-sm">
              <thead className="border-b border-slate-300 dark:border-slate-600"><tr><th className="py-2 pr-4 font-medium">{t('cat.col.cat')}</th><th className="pr-4 font-medium">{t('cat.col.total')}</th><th className="pr-4 font-medium">{t('cat.col.share')}</th><th className="font-medium">{t('cat.col.latest', { y: totals[0]?.lastFull ?? '' })}</th></tr></thead>
              <tbody className="divide-y divide-slate-200 tabular-nums dark:divide-slate-700">{totals.map((c) => (
                <tr key={c.k}><td className="py-2 pr-4 font-medium">{c.label}</td><td className="pr-4">{n(c.n)}</td><td className="pr-4">{c.share.toFixed(1)}%</td><td>{n(c.latest)}</td></tr>))}</tbody></table></div></section>
        </>)}
    </div>
  )
}
