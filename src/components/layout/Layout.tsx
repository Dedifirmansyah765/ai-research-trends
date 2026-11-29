import { useEffect, useState, type ReactNode, type FormEvent } from 'react'
import { NavLink, useLocation, useNavigate } from 'react-router-dom'
import { BarChart3, Compass, Info, LayoutDashboard, Layers, Menu, Moon, Search, Sun, TrendingUp, X } from 'lucide-react'
import { useI18n, type Key } from '../../i18n'
import { useTheme } from '../../contexts/Theme'

const NAV: { to: string; key: Key; icon: typeof Info }[] = [
  { to: '/', key: 'nav.overview', icon: LayoutDashboard }, { to: '/trends', key: 'nav.trends', icon: TrendingUp },
  { to: '/categories', key: 'nav.categories', icon: Layers }, { to: '/topics', key: 'nav.topics', icon: Compass },
  { to: '/forecast', key: 'nav.forecast', icon: BarChart3 }, { to: '/about', key: 'nav.about', icon: Info },
]

function Nav({ onNavigate }: { onNavigate?: () => void }) {
  const { t } = useI18n()
  return (
    <nav aria-label="Main" className="flex flex-col gap-1 px-3">
      {NAV.map(({ to, key, icon: Icon }) => (
        <NavLink key={to} to={to} end={to === '/'} onClick={onNavigate}
          className={({ isActive }) => `flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors duration-150 ${isActive ? 'bg-brand text-white' : 'text-slate-300 hover:bg-white/10'}`}>
          <Icon size={18} aria-hidden /> {t(key)}
        </NavLink>
      ))}
    </nav>
  )
}

const Logo = () => (
  <div className="flex items-center gap-2 px-6 py-5 text-white">
    <TrendingUp size={22} className="text-brand-light" aria-hidden />
    <span className="font-semibold tracking-tight">AI Research Trends</span>
  </div>
)

export default function Layout({ children }: { children: ReactNode }) {
  const { t, lang, setLang } = useI18n()
  const { dark, toggle } = useTheme()
  const [open, setOpen] = useState(false)
  const [q, setQ] = useState('')
  const nav = useNavigate()
  const { pathname } = useLocation()
  useEffect(() => {
    const item = NAV.find((n) => n.to !== '/' && (pathname === n.to || pathname.startsWith(n.to + '/')))
    document.title = item ? `${t(item.key)} · AI Research Trends` : 'AI Research Trends'
  }, [pathname, t])
  const submit = (e: FormEvent) => { e.preventDefault(); nav(`/topics${q.trim() ? `?q=${encodeURIComponent(q.trim())}` : ''}`) }

  return (
    <div className="min-h-screen">
      <aside className="fixed inset-y-0 left-0 hidden w-60 bg-navy lg:block"><Logo /><Nav /></aside>
      {open && (
        <div className="fixed inset-0 z-40 lg:hidden" role="dialog" aria-modal="true">
          <button className="absolute inset-0 bg-black/50" aria-label="Close" onClick={() => setOpen(false)} />
          <div className="relative h-full w-64 bg-navy"><button className="absolute right-3 top-4 text-white" aria-label="Close" onClick={() => setOpen(false)}><X /></button><Logo /><Nav onNavigate={() => setOpen(false)} /></div>
        </div>
      )}
      <div className="lg:pl-60">
        <header className="sticky top-0 z-30 flex items-center gap-3 border-b border-slate-200 bg-mist/90 px-4 py-3 backdrop-blur dark:border-slate-700 dark:bg-navy/90 sm:px-8">
          <button className="lg:hidden" aria-label={t('menu')} onClick={() => setOpen(true)}><Menu /></button>
          <form onSubmit={submit} role="search" className="relative max-w-md flex-1">
            <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate2" aria-hidden />
            <input value={q} onChange={(e) => setQ(e.target.value)} placeholder={t('search.placeholder')} aria-label={t('search.placeholder')}
              className="w-full rounded-md border border-slate-300 bg-white py-2 pl-9 pr-3 text-sm dark:border-slate-600 dark:bg-slate-800" />
          </form>
          <div className="ml-auto flex items-center gap-1">
            <button onClick={() => setLang(lang === 'en' ? 'id' : 'en')} aria-label={t('lang')} className="rounded-md px-2.5 py-1.5 text-sm font-medium hover:bg-slate-200 dark:hover:bg-slate-800">{lang === 'en' ? 'EN' : 'ID'}</button>
            <button onClick={toggle} aria-label={t('theme')} className="rounded-md p-2 hover:bg-slate-200 dark:hover:bg-slate-800">{dark ? <Sun size={18} /> : <Moon size={18} />}</button>
          </div>
        </header>
        <main>{children}</main>
        <footer className="border-t border-slate-200 px-5 py-6 text-sm text-slate2 dark:border-slate-700 dark:text-slate-400 sm:px-8"><p className="max-w-3xl">{t('footer')}</p></footer>
      </div>
    </div>
  )
}
