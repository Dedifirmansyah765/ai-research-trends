import { useMemo } from 'react'
import { useECharts } from './useECharts'
import { useTheme } from '../../contexts/Theme'

export interface ForecastSeries {
  years: string[]; actual: (number | null)[]; partial: (number | null)[]; base: (number | null)[]; upper: (number | null)[]
  names: { actual: string; partial: string; base: string; upper: string }
}

export default function ForecastChart({ s }: { s: ForecastSeries }) {
  const { dark } = useTheme()
  const option = useMemo(() => ({
    grid: { left: 8, right: 16, top: 40, bottom: 8, containLabel: true },
    legend: { top: 0, textStyle: { fontSize: 12 } },
    tooltip: { trigger: 'axis', valueFormatter: (v: number | null) => (v == null ? '–' : v.toLocaleString()) },
    xAxis: { type: 'category', data: s.years, boundaryGap: false },
    yAxis: { type: 'value', axisLabel: { formatter: (v: number) => (v >= 1000 ? `${v / 1000}K` : v) } },
    series: [
      { name: s.names.actual, type: 'line', showSymbol: false, data: s.actual, lineStyle: { width: 2.5, color: '#2563EB' }, itemStyle: { color: '#2563EB' } },
      { name: s.names.partial, type: 'line', symbol: 'circle', symbolSize: 11, data: s.partial, lineStyle: { width: 0 }, itemStyle: { color: '#F59E0B' } },
      { name: s.names.base, type: 'line', symbol: 'circle', symbolSize: 6, data: s.base, lineStyle: { width: 2, type: 'dashed', color: '#60A5FA' }, itemStyle: { color: '#60A5FA' } },
      { name: s.names.upper, type: 'line', symbol: 'none', data: s.upper, lineStyle: { width: 1.5, type: 'dotted', color: dark ? '#94A3B8' : '#64748B' }, itemStyle: { color: '#94A3B8' } },
    ],
  }), [s, dark])
  const ref = useECharts(option, dark)
  return <div ref={ref} role="img" aria-label="Line chart: AI publications, actual and forecast scenarios" className="h-[340px] w-full sm:h-[400px]" />
}
