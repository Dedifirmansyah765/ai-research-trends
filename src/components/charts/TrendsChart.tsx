import { useMemo } from 'react'
import { useECharts } from './useECharts'
import { useTheme } from '../../contexts/Theme'
import type { YearPoint } from './GrowthChart'

export type Mode = 'line' | 'area' | 'bar'

export default function TrendsChart({ data, mode, partialLabel, unit }: { data: YearPoint[]; mode: Mode; partialLabel: string; unit: string }) {
  const { dark } = useTheme()
  const option = useMemo(() => ({
    grid: { left: 8, right: 16, top: 16, bottom: 8, containLabel: true },
    tooltip: {
      trigger: 'axis',
      formatter: (p: { dataIndex: number }[]) => {
        const d = data[p[0].dataIndex]
        return `<b>${d.year}</b><br/>${d.n.toLocaleString()} ${unit}${d.partial ? `<br/><i>${partialLabel}</i>` : ''}`
      },
    },
    xAxis: { type: 'category', data: data.map((d) => d.year), boundaryGap: mode === 'bar' },
    yAxis: { type: 'value', axisLabel: { formatter: (v: number) => (v >= 1000 ? `${v / 1000}K` : v) } },
    series: [{
      type: mode === 'bar' ? 'bar' : 'line', showSymbol: true, symbol: 'none',
      lineStyle: { width: 2.5, color: '#2563EB' }, itemStyle: { color: '#2563EB' },
      areaStyle: mode === 'area' ? { color: dark ? 'rgba(96,165,250,0.2)' : 'rgba(37,99,235,0.15)' } : undefined,
      data: data.map((d) => (d.partial ? { value: d.n, symbol: 'circle', symbolSize: 10, itemStyle: { color: '#F59E0B' } } : d.n)),
    }],
  }), [data, mode, dark, partialLabel, unit])
  const ref = useECharts(option, dark)
  return <div ref={ref} role="img" aria-label="Chart of AI publications per year" className="h-[340px] w-full sm:h-[400px]" />
}
