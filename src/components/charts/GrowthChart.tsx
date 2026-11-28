import { useMemo } from 'react'
import { useECharts } from './useECharts'
import { useTheme } from '../../contexts/Theme'

export interface YearPoint { year: string; n: number; partial: boolean }

export default function GrowthChart({ data, partialLabel, unit }: { data: YearPoint[]; partialLabel: string; unit: string }) {
  const { dark } = useTheme()
  const option = useMemo(() => ({
    grid: { left: 8, right: 16, top: 16, bottom: 56, containLabel: true },
    tooltip: {
      trigger: 'axis',
      formatter: (p: { dataIndex: number }[]) => {
        const d = data[p[0].dataIndex]
        return `<b>${d.year}</b><br/>${d.n.toLocaleString()} ${unit}${d.partial ? `<br/><i>${partialLabel}</i>` : ''}`
      },
    },
    xAxis: { type: 'category', data: data.map((d) => d.year), boundaryGap: false },
    yAxis: { type: 'value', axisLabel: { formatter: (v: number) => (v >= 1000 ? `${v / 1000}K` : v) } },
    dataZoom: [{ type: 'inside' }, { type: 'slider', height: 22, bottom: 8 }],
    series: [{
      type: 'line', smooth: false, showSymbol: false, lineStyle: { width: 2.5, color: '#2563EB' },
      areaStyle: { color: dark ? 'rgba(96,165,250,0.18)' : 'rgba(37,99,235,0.12)' },
      data: data.map((d) => d.partial
        ? { value: d.n, symbol: 'circle', symbolSize: 11, itemStyle: { color: '#F59E0B' } } : d.n),
      markArea: data.some((d) => d.partial) ? {
        silent: true, itemStyle: { color: 'rgba(245,158,11,0.12)' },
        data: [[{ xAxis: data.find((d) => d.partial)!.year }, { xAxis: data[data.length - 1].year }]],
      } : undefined,
    }],
  }), [data, dark, partialLabel, unit])
  const ref = useECharts(option, dark)
  return <div ref={ref} role="img" aria-label="Line chart of AI publications per year" className="h-[340px] w-full sm:h-[400px]" />
}
