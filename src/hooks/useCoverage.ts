import { useI18n } from '../i18n'
import type { Metadata } from '../types'
import { useNode } from './useNode'

export interface Coverage {
  year: number | null          // tahun cakupan terakhir
  partialYear: number | null   // tahun parsial (null jika bulan terakhir adalah Desember)
  start: number | null
  monthLong: string            // nama bulan terakhir, mis. "November"
  monthYear: string            // mis. "November 2026"
  windowRecent: string         // jendela momentum terbaru, mis. "Dec 2025–Nov 2026"
  noisePct: number | null
}

const fmt = (iso: string | undefined, loc: string, o: Intl.DateTimeFormatOptions) => {
  const m = iso?.match(/^(\d{4})-(\d{2})/)
  return m ? new Date(+m[1], +m[2] - 1, 1).toLocaleDateString(loc, o) : ''
}

/** Periode data dibaca dari public/metadata, bukan ditulis tetap, supaya ikut berubah setiap pembaruan bulanan. */
export function useCoverage(): Coverage {
  const { lang } = useI18n()
  const loc = lang === 'id' ? 'id-ID' : 'en-US'
  const { data: m } = useNode<Metadata>('public/metadata')
  const end = m?.coverage_end?.match(/^(\d{4})-(\d{2})/)
  const year = end ? +end[1] : null
  const month = end ? +end[2] : null
  const [a, b] = (m?.momentum_method?.window_recent ?? '').split('..')
  return {
    year, partialYear: year && month && month < 12 ? year : null, start: m?.coverage_start ?? null,
    monthLong: fmt(m?.coverage_end, loc, { month: 'long' }),
    monthYear: fmt(m?.coverage_end, loc, { month: 'long', year: 'numeric' }),
    windowRecent: a && b ? `${fmt(a, loc, { month: 'short', year: 'numeric' })}–${fmt(b, loc, { month: 'short', year: 'numeric' })}` : '',
    noisePct: m?.noise_share_latest_year != null ? Math.round(m.noise_share_latest_year * 100) : null,
  }
}
