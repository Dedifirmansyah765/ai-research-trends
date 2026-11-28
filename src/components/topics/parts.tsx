import { ArrowDownRight, ArrowUpRight, CircleHelp, Minus } from 'lucide-react'
import { useI18n, type Key } from '../../i18n'
import type { Momentum, TopicIndexItem } from '../../types'

export function topicName(it: TopicIndexItem, lang: 'en' | 'id') {
  if (lang === 'id' && it.label) return it.label
  const kws = it.keywords ?? []
  const uniq = kws.filter((k) => !kws.some((o) => o !== k && o.includes(k))).slice(0, 3)
  const s = uniq.join(' · ')
  return s ? s.charAt(0).toUpperCase() + s.slice(1) : it.label || it.id
}

const STYLE: Record<Momentum, { icon: typeof Minus; cls: string; key: Key }> = {
  increasing: { icon: ArrowUpRight, cls: 'text-emerald-700 dark:text-emerald-400', key: 'mom.increasing' },
  decreasing: { icon: ArrowDownRight, cls: 'text-rose-700 dark:text-rose-400', key: 'mom.decreasing' },
  stable: { icon: Minus, cls: 'text-slate-600 dark:text-slate-300', key: 'mom.stable' },
  insufficient_data: { icon: CircleHelp, cls: 'text-amber-700 dark:text-amber-400', key: 'mom.insufficient' },
  unknown: { icon: CircleHelp, cls: 'text-slate2', key: 'mom.unknown' },
}

export function MomentumChip({ m }: { m: Momentum }) {
  const { t } = useI18n()
  const { icon: Icon, cls, key } = STYLE[m] ?? STYLE.unknown
  return <span className={`inline-flex items-center gap-1 text-sm font-medium ${cls}`}><Icon size={16} aria-hidden />{t(key)}</span>
}

export function Spark({ values }: { values?: number[] }) {
  if (!values || values.length < 2 || Math.max(...values) === 0) return <span className="inline-block h-7 w-24" />
  const max = Math.max(...values), w = 96, h = 28
  const pts = values.map((v, i) => `${(i / (values.length - 1)) * w},${h - 2 - (v / max) * (h - 4)}`).join(' ')
  return <svg width={w} height={h} viewBox={`0 0 ${w} ${h}`} aria-hidden><polyline points={pts} fill="none" stroke="#2563EB" strokeWidth="1.8" strokeLinejoin="round" /></svg>
}
