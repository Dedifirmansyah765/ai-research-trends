import { ChevronRight } from 'lucide-react'
import { Fragment } from 'react'
import { useI18n } from '../../i18n'
import { useNode } from '../../hooks/useNode'
import type { Metadata } from '../../types'
import { useCoverage } from '../../hooks/useCoverage'
import { REFS, TXT } from './content'

function Defs({ items }: { items: string[][] }) {
  return <dl className="mt-3 divide-y divide-slate-200 border-y border-slate-200 dark:divide-slate-700 dark:border-slate-700">
    {items.map(([k, v]) => <div key={k} className="grid gap-1 py-3 sm:grid-cols-[14rem_1fr] sm:gap-x-4"><dt className="font-medium">{k}</dt><dd className="text-slate2 dark:text-slate-300">{v}</dd></div>)}</dl>
}

export default function About() {
  const { lang } = useI18n()
  const cov = useCoverage()
  const fill = (s: string) => s.replace('{y}', String(cov.partialYear ?? cov.year ?? '')).replace('{m}', cov.monthLong || '…').replace('{noise}', String(cov.noisePct ?? '…'))
  const T = TXT[lang]
  const loc = lang === 'id' ? 'id-ID' : 'en-US'
  const m = useNode<Metadata>('public/metadata').data
  const H = ({ id, children }: { id: string; children: string }) => <h2 id={id} className="mt-12 text-xl font-semibold">{children}</h2>
  const P = ({ children }: { children: string }) => <p className="mt-2 max-w-3xl text-slate2 dark:text-slate-300">{children}</p>
  const meta: string[][] = m ? [
    [T.tr.ver, m.dataset_version ?? '–'], [T.tr.upd, m.last_updated ? new Date(m.last_updated).toLocaleDateString(loc, { year: 'numeric', month: 'long', day: 'numeric' }) : '–'],
    [T.tr.cov, `${m.coverage_start ?? ''} – ${(() => { const e = m.coverage_end?.match(/^(\d{4})-(\d{2})/); return e ? new Date(+e[1], +e[2] - 1, 1).toLocaleDateString(loc, { month: 'short', year: 'numeric' }) : '' })()}`],
    ...(m.total_articles != null ? [[T.tr.all, m.total_articles.toLocaleString(loc)]] : []), [T.tr.ai, m.total_ai_articles != null ? m.total_ai_articles.toLocaleString(loc) : '–'],
    [T.tr.top, m.total_topics != null ? `${m.total_topics} (${m.topics_legacy_model ?? '–'} ${T.tr.tm} + ${m.topics_emerging_model ?? '–'} ${T.tr.te})` : '–'],
  ] : []
  return (
    <div className="mx-auto max-w-4xl px-5 py-8 sm:px-8 sm:py-10">
      <h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">{T.title}</h1>
      <H id="a1">{T.purposeH}</H><P>{T.purpose}</P>
      <H id="a2">{T.dataH}</H><P>{T.data}</P>
      <H id="a3">{T.catsH}</H><P>{T.cats}</P><Defs items={T.catList} />
      <H id="a4">{T.preH}</H><ol className="mt-2 list-decimal space-y-1 pl-5 text-slate2 dark:text-slate-300">{T.pre.map((x) => <li key={x}>{x}</li>)}</ol>
      <H id="a5">{T.flowH}</H>
      <ol className="mt-3 flex flex-wrap items-center gap-y-2 text-sm font-medium">{T.flow.map((x, i) => (
        <Fragment key={x}><li className="rounded-md border border-slate-300 px-3 py-1.5 dark:border-slate-600">{x}</li>{i < T.flow.length - 1 && <ChevronRight size={16} className="mx-1 text-slate2" aria-hidden />}</Fragment>))}</ol>
      <H id="a6">{T.topicH}</H><P>{T.topicIntro}</P><Defs items={T.topic} />
      <H id="a7">{T.fcH}</H><P>{T.fcIntro}</P><Defs items={T.fc} />
      <H id="a8">{T.evH}</H><Defs items={T.ev} />
      <H id="a8b">{T.qualH}</H><P>{T.qualIntro}</P><Defs items={T.qual} />
      <H id="a9">{T.limH}</H><ul className="mt-2 max-w-3xl list-disc space-y-1 pl-5 text-slate2 dark:text-slate-300">{T.lim.map((x) => <li key={x}>{fill(x)}</li>)}</ul>
      {meta.length > 0 && (<><H id="a10">{T.trH}</H><Defs items={meta} /></>)}
      <H id="a11">{T.refH}</H>
      <ul className="mt-3 space-y-2 text-sm">{REFS.map(([txt, url]) => <li key={url}>{txt} <a href={url} target="_blank" rel="noreferrer" className="break-all text-brand hover:underline dark:text-brand-light">{url}</a></li>)}</ul>
    </div>
  )
}
