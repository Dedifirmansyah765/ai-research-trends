import { useEffect, useRef, type ReactNode } from 'react'
import { useLocation } from 'react-router-dom'

// Urutan sama dengan menu samping: bergerak maju ke kanan, mundur ke kiri.
const ORDER = ['/', '/trends', '/categories', '/topics', '/forecast', '/about']

function rank(path: string) {
  if (path === '/') return 0
  const i = ORDER.findIndex((o, k) => k > 0 && (path === o || path.startsWith(o + '/')))
  return i < 0 ? 0 : i
}

/** Animasi masuk halaman. Dinonaktifkan otomatis oleh prefers-reduced-motion (lihat index.css). */
export default function PageTransition({ children }: { children: ReactNode }) {
  const { pathname } = useLocation()
  const prev = useRef<{ path: string; rank: number } | null>(null)
  const r = rank(pathname)
  const last = prev.current
  const cls = !last || last.path === pathname ? '' : r > last.rank ? 'page-forward' : r < last.rank ? 'page-back' : 'page-up'

  useEffect(() => {
    prev.current = { path: pathname, rank: r }
    window.scrollTo(0, 0)
  }, [pathname, r])

  return <div key={pathname} className={cls}>{children}</div>
}
