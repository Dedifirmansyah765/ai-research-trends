import { useMemo } from 'react'
import { Link } from 'react-router-dom'
import { useI18n } from '../../i18n'
import { useNode } from '../../hooks/useNode'
import { useCountUp } from '../../hooks/useCountUp'
import { firebaseConfigured } from '../../services/firebase/client'
import GrowthChart, { type YearPoint } from '../../components/charts/GrowthChart'
import type { Metadata, YearlyStats } from '../../types'

function Kpi({ label, value }: { label: string; value: string }) {
  return (
    <div className="py-4 pl-0 pr-3 sm:px-5 sm:first:pl-0">
      <dd className="whitespace-nowrap text-lg font-semibold tabular-nums sm:text-xl lg:text-2xl xl:text-3xl">{value}</dd>
      <dt className="mt-1 text-sm text-slate2 dark:text-slate-400">{label}</dt>
    </div>
  )
}

export default function Overview() {
  const { t, lang } = useI18n()
  const meta = useNode<Metadata>('public/metadata')
  const years = useNode<YearlyStats>('public/yearly_stats')
  const pubs = useCountUp(meta.data?.total_ai_articles)
  const topics = useCountUp(meta.data?.total_topics)
  const locale = lang === 'id' ? 'id-ID' : 'en-US'

  const points: YearPoint[] = useMemo(() => Object.entries(years.data ?? {})
    .sort(([a], [b]) => Number(a) - Number(b))
    .map(([year, v]) => ({ year, n: v.ai_articles, partial: Boolean(v.partial) })), [years.data])

  const m = meta.data
  const end = m?.coverage_end?.match(/^(\d{4})-(\d{2})/)
  const endMonth = end ? new Date(+end[1], +end[2] - 1, 1).toLocaleDateString(locale, { month: 'long', year: 'numeric' }) : ''
  const updated = m?.last_updated ? new Date(m.last_updated).toLocaleDateString(locale, { year: 'numeric', month: 'short', day: 'numeric' }) : '–'
  const approx = m?.total_ai_articles ? `${Math.floor(m.total_ai_articles / 1000)}K+` : '…'

  const status = !firebaseConfigured ? t('state.noconfig') : years.error || meta.error ? t('state.error') : null

  return (
    <div className="mx-auto max-w-6xl px-5 py-8 sm:px-8 sm:py-12">
      <h1 className="max-w-3xl text-4xl font-semibold leading-tight tracking-tight sm:text-5xl">{t('hero.title')}</h1>
      <p className="mt-4 max-w-2xl text-lg text-slate2 dark:text-slate-300">{t('hero.sub', { n: approx })}</p>
      <div className="mt-6 flex flex-wrap gap-3">
        <Link to="/topics" className="rounded-md bg-brand px-4 py-2.5 font-medium text-white hover:bg-blue-700">{t('hero.cta1')}</Link>
        <Link to="/forecast" className="rounded-md border border-slate-300 px-4 py-2.5 font-medium hover:bg-white dark:border-slate-600 dark:hover:bg-slate-800">{t('hero.cta2')}</Link>
      </div>

      <dl className="stagger mt-10 grid grid-cols-2 divide-slate-200 border-y border-slate-200 dark:divide-slate-700 dark:border-slate-700 sm:grid-cols-4 sm:divide-x">
        <Kpi label={t('kpi.pubs')} value={m?.total_ai_articles != null ? pubs.toLocaleString(locale) : '–'} />
        <Kpi label={t('kpi.topics')} value={m?.total_topics != null ? String(topics) : '–'} />
        <Kpi label={t('kpi.period')} value={m?.coverage_start ? `${m.coverage_start}–${end?.[1] ? end[1] : ''}`.replace(/–$/, '') : '–'} />
        <Kpi label={t('kpi.updated')} value={updated} />
      </dl>

      <section className="mt-10" aria-labelledby="growth">
        <h2 id="growth" className="text-xl font-semibold">{t('growth.title')}</h2>
        <p className="mt-1 max-w-2xl text-sm text-slate2 dark:text-slate-400">{t('growth.desc')}</p>
        <div className="mt-4">
          {status ? <p role="alert" className="rounded-md border border-amber-300 bg-amber-50 p-4 text-amber-900 dark:border-amber-700 dark:bg-amber-950 dark:text-amber-200">{status}</p>
            : years.loading ? <div className="h-[340px] animate-pulse rounded-md bg-slate-200 dark:bg-slate-800 sm:h-[400px]" aria-busy="true" />
            : points.length === 0 ? <p className="text-slate2">{t('state.empty')}</p>
            : <><GrowthChart data={points} unit={t('growth.articles')} partialLabel={t('growth.partial', { m: endMonth })} /><p className="mt-2 text-sm text-slate2 dark:text-slate-400"><span className="mr-1.5 inline-block h-2.5 w-2.5 rounded-full bg-amber-500" aria-hidden />2026: {t('growth.partial', { m: endMonth })}</p></>}
        </div>
      </section>
    </div>
  )
}
// PATCH_UI_V1
