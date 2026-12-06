import { useMemo } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ArrowLeft } from 'lucide-react'
import { useI18n } from '../../i18n'
import { useNode } from '../../hooks/useNode'
import GrowthChart, { type YearPoint } from '../../components/charts/GrowthChart'
import { MomentumChip, topicName } from '../../components/topics/parts'
import { useCoverage } from '../../hooks/useCoverage'
import type { TopicDetail as Detail, TopicExample, TopicIndexItem } from '../../types'

export default function TopicDetail() {
  const { id = '' } = useParams()
  const { t, lang } = useI18n()
  const cov = useCoverage()
  const idx = useNode<TopicIndexItem>(`public/topic_index/${id}`)
  const det = useNode<Detail>(`public/topic_details/${id}`)
  const ex = useNode<TopicExample[]>(`public/topic_examples/${id}`)
  const it = idx.data
  const points: YearPoint[] = useMemo(() => {
    const y = det.data?.yearly ?? {}
    const yrs = Object.keys(y).map(Number)
    if (!yrs.length) return []
    const out: YearPoint[] = []
    for (let k = Math.min(...yrs); k <= (cov.year ?? Math.max(...yrs)); k++) out.push({ year: String(k), n: y[String(k)] ?? 0, partial: k === cov.partialYear })
    return out
  }, [det.data, cov.year, cov.partialYear])
  const loc = lang === 'id' ? 'id-ID' : 'en-US'
  const m = det.data?.momentum
  const Stat = ({ label, value }: { label: string; value: string }) => (
    <div className="py-3 pr-6"><dd className="text-xl font-semibold tabular-nums">{value}</dd><dt className="text-sm text-slate2 dark:text-slate-400">{label}</dt></div>)

  return (
    <div className="mx-auto max-w-5xl px-5 py-8 sm:px-8 sm:py-10">
      <Link to="/topics" className="inline-flex items-center gap-1 text-sm text-brand hover:underline dark:text-brand-light"><ArrowLeft size={16} aria-hidden />{t('topic.back')}</Link>
      {idx.loading || det.loading ? <p className="mt-6 text-slate2">{t('state.loading')}</p>
        : idx.error || det.error ? <p role="alert" className="mt-6">{t('state.error')}</p>
        : !it ? <p className="mt-6">{t('state.empty')}</p> : (<>
          <h1 className="mt-4 text-3xl font-semibold tracking-tight sm:text-4xl">{topicName(it, lang)}</h1>
          <p className="mt-1 text-slate2">{it.id} · {t(it.source === 'legacy_model' ? 'topic.model.legacy' : 'topic.model.emerging')}</p>
          <ul className="mt-4 flex flex-wrap gap-2" aria-label={t('topic.keywords')}>
            {(it.keywords ?? []).map((k) => <li key={k} className="rounded-full bg-slate-200 px-3 py-1 text-sm dark:bg-slate-800">{k}</li>)}
          </ul>
          <dl className="mt-6 flex flex-wrap divide-x divide-slate-200 border-y border-slate-200 dark:divide-slate-700 dark:border-slate-700 [&>div+div]:pl-6">
            <Stat label={t('topic.articles')} value={it.total.toLocaleString(loc)} />
            <Stat label={t('topic.firstSeen')} value={String(it.first_year ?? '–')} />
            <Stat label={t('topic.lastSeen')} value={String(it.last_year ?? '–')} />
            {m?.share_change_pp != null && m.direction !== 'insufficient_data' && <Stat label={t('topic.shareChange')} value={`${m.share_change_pp > 0 ? '+' : ''}${m.share_change_pp.toFixed(2)} pp`} />}
          </dl>
          <div className="mt-4"><span className="mr-2 text-sm text-slate2">{t('topic.momentum')}:</span><MomentumChip m={it.momentum} /></div>
          <p className="mt-2 max-w-2xl text-sm text-slate2 dark:text-slate-400">{t('topic.shareNote', { w: cov.windowRecent })}</p>
          <section className="mt-8" aria-labelledby="yr"><h2 id="yr" className="text-xl font-semibold">{t('topic.yearly')}</h2>
            <div className="mt-3">{points.length ? <GrowthChart data={points} unit={t('growth.articles')} partialLabel={t('growth.partial', { m: cov.monthYear })} /> : <p className="text-slate2">{t('state.empty')}</p>}</div></section>
          {Array.isArray(ex.data) && ex.data.length > 0 && (
            <section className="mt-8" aria-labelledby="exs"><h2 id="exs" className="text-xl font-semibold">{t('topic.examples')}</h2>
              <p className="mt-1 max-w-3xl text-sm text-slate2 dark:text-slate-400">{t('topic.examplesNote')}</p>
              <ul className="mt-3 divide-y divide-slate-200 border-y border-slate-200 dark:divide-slate-700 dark:border-slate-700">
                {ex.data.map((e) => (
                  <li key={e.id} className="py-3">
                    <a href={`https://arxiv.org/abs/${e.id}`} target="_blank" rel="noreferrer" className="font-medium text-brand hover:underline dark:text-brand-light">{e.title}</a>
                    <div className="text-sm text-slate2 dark:text-slate-400">arXiv:{e.id} · {(e.created || '').slice(0, 7)}</div>
                  </li>))}
              </ul></section>)}
        </>)}
    </div>
  )
}
