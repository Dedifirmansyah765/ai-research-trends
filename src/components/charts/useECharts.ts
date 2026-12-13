import { useEffect, useRef } from 'react'
import type { ECharts, EChartsCoreOption } from 'echarts/core'

// ECharts (sekitar 360 KB) dimuat saat grafik pertama kali dibutuhkan, bukan saat halaman dibuka,
// supaya teks dan angka ringkasan tampil lebih dulu. Wadah grafik punya tinggi tetap, jadi tidak ada pergeseran tata letak.
const load = () => import('./echartsSetup').then((m) => m.default)

export function useECharts(option: EChartsCoreOption | null, dark: boolean) {
  const el = useRef<HTMLDivElement>(null)
  useEffect(() => {
    if (!el.current || !option) return
    const node = el.current
    let alive = true
    let chart: ECharts | undefined
    let ro: ResizeObserver | undefined
    load().then((echarts) => {
      if (!alive) return
      chart = echarts.init(node, dark ? 'dark' : undefined, { renderer: 'canvas' })
      chart.setOption({ backgroundColor: 'transparent', ...option })
      ro = new ResizeObserver(() => chart?.resize())
      ro.observe(node)
    })
    return () => { alive = false; ro?.disconnect(); chart?.dispose() }
  }, [option, dark])
  return el
}
