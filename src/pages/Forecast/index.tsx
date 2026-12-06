import { useMemo } from 'react'
import { Link } from 'react-router-dom'
import { TriangleAlert } from 'lucide-react'
import { useI18n, type Key } from '../../i18n'
import { useNode } from '../../hooks/useNode'
import { firebaseConfigured } from '../../services/firebase/client'
import ForecastChart from '../../components/charts/ForecastChart'
import type { YearlyStats } from '../../types'
import { useCoverage } from '../../hooks/useCoverage'

type Band = { dasar: number; atas: number; datar: number }
type Annual = Record<string, number | string | Band>
type Mdl = { mae: number; rmse: number; mase: number; menang_dari_naive?: number }
type Backtest = { keterangan?: string; model?: Record<string, Mdl> }
type Row = { jenis: 'lama' | 'baru'; id: number; label: string; artikel_12bln: number; perubahan_poin: number }
type Topics = { naik?: Row[]; turun?: Row[] }
type Valid = Record<string, unknown>
const ROLE: Record<string, Key> = { prophet: 'fc.role.prophet', naive: 'fc.role.naive', arima: 'fc.role.arima', ma12: 'fc.role.ma12' }
const NAME: Record<string, string> = { prophet: 'Prophet', naive: 'Naive', arima: 'ARIMA', ma12: 'MA12' }

function Bar({ v, max }: { v: number; max: number }) {
  return <div className="h-2 rounded-sm bg-brand" style={{ width: `${Math.max(3, (v / max) * 100)}%` }} aria-hidden />
}

export default function Forecast() {
  const { t, lang } = useI18n()
  const cov = useCoverage()
  const loc = lang === 'id' ? 'id-ID' : 'en-US'
  const annual = useNode<Annual>('public/forecasts/annual_forecast')
  const yearly = useNode<YearlyStats>('public/yearly_stats')
  const bt = useNode<Backtest>('public/forecasts/model_evaluation/backtest')
  const val = useNode<Valid>('public/forecasts/model_evaluation/validation')
  const mom = useNode<Topics>('public/forecasts/topic_forecast/momentum')
  const n = (v: number) => v.toLocaleString(loc)

  const series = useMemo(() => {
    const a = annual.data, y = yearly.data
    if (!a || !y) return null
    const years = Array.from({ length: 19 }, (_, i) => String(2010 + i))
    const est = a['2026_perkiraan_setahun'] as number, b27 = a['2027'] as Band, b28 = a['2028'] as Band
    const at = (k: string) => (k <= '2025' ? y[k]?.ai_articles ?? null : null)
    return {
      years, actual: years.map(at),
      partial: years.map((k) => (k === '2026' ? (a['2026_aktual_jan_okt'] as number) : null)),
      base: years.map((k) => (k === '2025' ? y['2025']?.ai_articles ?? null : k === '2026' ? est : k === '2027' ? b27?.dasar : k === '2028' ? b28?.dasar : null)),
      upper: years.map((k) => (k === '2026' ? est : k === '2027' ? b27?.atas : k === '2028' ? b28?.atas : null)),
      names: { actual: t('fc.s.actual'), partial: t('fc.s.partial'), base: t('fc.s.base'), upper: t('fc.s.upper') },
    }
  }, [annual.data, yearly.data, t])

  const models = Object.entries(bt.data?.model ?? {}).filter(([k]) => k in ROLE).sort((x, y) => x[1].mae - y[1].mae)
  const best = models[0]
  const maxErr = Math.max(0, ...models.map(([, m]) => m.rmse))
  const a = annual.data
  const fail = !firebaseConfigured ? t('state.noconfig') : annual.error || yearly.error ? t('state.error') : null
  const list = (rows: Row[] | undefined, up: boolean) => (rows ?? []).slice(0, 10).map((r) => (
    <li key={`${r.jenis}${r.id}`} className="flex items-baseline justify-between gap-3 py-2">
      <Link to={`/topics/${r.jenis === 'lama' ? 't' : 'e'}${r.id}`} className="min-w-0 truncate hover:underline">{r.label}</Link>
      <span className={`shrink-0 text-sm tabular-nums ${up ? 'text-emerald-700 dark:text-emerald-400' : 'text-rose-700 dark:text-rose-400'}`}>{r.perubahan_poin > 0 ? '+' : ''}{r.perubahan_poin.toFixed(2)} pp</span>
    </li>))

  return (
    <div className="mx-auto max-w-6xl px-5 py-8 sm:px-8 sm:py-10">
      <h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">{t('fc.title')}</h1>
      <p role="note" className="mt-4 flex max-w-3xl items-start gap-2 rounded-md border border-amber-300 bg-amber-50 p-3 text-amber-900 dark:border-amber-700 dark:bg-amber-950 dark:text-amber-200">
        <TriangleAlert size={18} className="mt-0.5 shrink-0" aria-hidden />{t('fc.warning')}</p>

      <section className="mt-10" aria-labelledby="f1"><h2 id="f1" className="text-xl font-semibold">{t('fc.overall')}</h2>
        <p className="mt-1 max-w-3xl text-sm text-slate2 dark:text-slate-400">{t('fc.overallNote')}</p>
        <div className="mt-4">{fail ? <p role="alert">{fail}</p> : series ? <ForecastChart s={series} /> : <div className="h-[340px] animate-pulse rounded-md bg-slate-200 dark:bg-slate-800" aria-busy="true" />}</div>
        {a && (<div className="mt-4 overflow-x-auto"><table className="w-full min-w-[28rem] text-left text-sm">
          <thead className="border-b border-slate-300 dark:border-slate-600"><tr><th className="py-2 pr-4 font-medium">{t('fc.col.year')}</th><th className="py-2 pr-4 font-medium">{t('fc.col.base')}</th><th className="py-2 pr-4 font-medium">{t('fc.col.upper')}</th><th className="py-2 font-medium">{t('fc.col.flat')}</th></tr></thead>
          <tbody className="divide-y divide-slate-200 tabular-nums dark:divide-slate-700">
            <tr><td className="py-2 pr-4">2026 ({t('fc.est')})</td><td className="pr-4">{n(a['2026_perkiraan_setahun'] as number)}</td><td className="pr-4">–</td><td>–</td></tr>
            {(['2027', '2028'] as const).map((k) => { const b = a[k] as Band; return b ? <tr key={k}><td className="py-2 pr-4">{k}</td><td className="pr-4">{n(b.dasar)}</td><td className="pr-4">{n(b.atas)}</td><td>{n(b.datar)}</td></tr> : null })}
          </tbody></table>
          <p className="mt-2 max-w-3xl text-xs text-slate2 dark:text-slate-400">{t('fc.upperNote')} {t('fc.modelName')}</p></div>)}
      </section>

      <section className="mt-12" aria-labelledby="f2"><h2 id="f2" className="text-xl font-semibold">{t('fc.model.title')}</h2>
        <p className="mt-1 max-w-3xl text-sm text-slate2 dark:text-slate-400">{t('fc.model.note')}</p>
        {bt.error ? <p role="alert" className="mt-3">{t('state.error')}</p> : !best ? <p className="mt-3 text-slate2">{bt.loading ? t('state.loading') : t('state.empty')}</p> : (<>
          <p className="mt-3 font-medium">{t('fc.best', { m: NAME[best[0]], v: best[1].mae.toFixed(2) })}</p>
          <div className="mt-3 overflow-x-auto"><table className="w-full min-w-[34rem] text-left text-sm">
            <thead className="border-b border-slate-300 dark:border-slate-600"><tr><th className="py-2 pr-4 font-medium">{t('fc.col.model')}</th><th className="pr-4 font-medium">MAE</th><th className="pr-4 font-medium">RMSE</th><th className="font-medium">{t('fc.col.beat')}</th></tr></thead>
            <tbody className="divide-y divide-slate-200 dark:divide-slate-700">{models.map(([k, m]) => (
              <tr key={k}><td className="py-2.5 pr-4"><b>{NAME[k]}</b><div className="text-xs text-slate2">{t(ROLE[k])}</div></td>
                <td className="w-40 pr-4"><div className="tabular-nums">{m.mae.toFixed(2)}</div><Bar v={m.mae} max={maxErr} /></td>
                <td className="w-40 pr-4"><div className="tabular-nums">{m.rmse.toFixed(2)}</div><Bar v={m.rmse} max={maxErr} /></td>
                <td className="tabular-nums">{m.menang_dari_naive != null ? `${Math.round(m.menang_dari_naive * 100)}%` : '–'}</td></tr>))}</tbody></table></div>
          <p className="mt-2 text-xs text-slate2 dark:text-slate-400">{t('fc.lowerBetter')}</p></>)}
      </section>

      <section className="mt-12" aria-labelledby="f3"><h2 id="f3" className="text-xl font-semibold">{t('fc.topics.title')}</h2>
        <p className="mt-1 max-w-3xl text-sm text-slate2 dark:text-slate-400">{t('fc.topics.note')}</p>
        <div className="mt-4 grid gap-8 md:grid-cols-2">
          <div><h3 className="font-medium text-emerald-700 dark:text-emerald-400">{t('fc.up')}</h3><ul className="mt-1 divide-y divide-slate-200 dark:divide-slate-700">{list(mom.data?.naik, true)}</ul></div>
          <div><h3 className="font-medium text-rose-700 dark:text-rose-400">{t('fc.down')}</h3><ul className="mt-1 divide-y divide-slate-200 dark:divide-slate-700">{list(mom.data?.turun, false)}</ul></div>
        </div></section>

      <section className="mt-12" aria-labelledby="f4"><h2 id="f4" className="text-xl font-semibold">{t('fc.lim.title')}</h2>
        <ul className="mt-2 max-w-3xl list-disc space-y-1 pl-5 text-slate2 dark:text-slate-300">
          {(['fc.lim1', 'fc.lim2', 'fc.lim3', 'fc.lim4'] as Key[]).map((k) => <li key={k}>{t(k, { noise: cov.noisePct ?? '…', y: cov.year ?? '' })}</li>)}</ul>
        {val.data && (<div className="mt-4 max-w-3xl text-sm text-slate2 dark:text-slate-400"><p className="font-medium text-navy dark:text-slate-100">{t('fc.val.title')}{lang === 'en' ? ` ${t('fc.val.raw')}` : ''}</p>
          <ul className="mt-1 list-disc space-y-1 pl-5">{['total_ets_galat_1_tahun', 'total_ets_galat_2_tahun', 'peringkat_momentum_top20_tepat', 'arah_naik_turun'].map((k) => typeof val.data![k] === 'string' ? <li key={k}>{val.data![k] as string}</li> : null)}</ul></div>)}
      </section>
    </div>
  )
}
