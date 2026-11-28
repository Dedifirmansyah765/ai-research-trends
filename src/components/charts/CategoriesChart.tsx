import { useMemo } from 'react'
import { useECharts } from './useECharts'
import { useTheme } from '../../contexts/Theme'

const COLORS = ['#2563EB', '#60A5FA', '#0D9488', '#F59E0B', '#8B5CF6']

export default function CategoriesChart({ years, series, percent }: { years: string[]; series: { name: string; values: number[] }[]; percent: boolean }) {
  const { dark } = useTheme()
  const option = useMemo(() => ({
    color: COLORS,
    grid: { left: 8, right: 16, top: 44, bottom: 8, containLabel: true },
    legend: { top: 0, textStyle: { fontSize: 12 } },
    tooltip: { trigger: 'axis', valueFormatter: (v: number) => (percent ? `${v.toFixed(1)}%` : v.toLocaleString()) },
    xAxis: { type: 'category', data: years, boundaryGap: false },
    yAxis: { type: 'value', axisLabel: { formatter: (v: number) => (percent ? `${v}%` : v >= 1000 ? `${v / 1000}K` : v) } },
    series: series.map((s) => ({ name: s.name, type: 'line', showSymbol: false, lineStyle: { width: 2.2 }, data: s.values })),
  }), [years, series, percent])
  const ref = useECharts(option, dark)
  return <div ref={ref} role="img" aria-label="Line chart of AI publications by arXiv category per year" className="h-[340px] w-full sm:h-[400px]" />
}
