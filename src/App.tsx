import { lazy, Suspense } from 'react'
import { Route, Routes } from 'react-router-dom'
import Layout from './components/layout/Layout'
import NotBuilt from './pages/NotBuilt'
import PageTransition from './components/layout/PageTransition'

const Overview = lazy(() => import('./pages/Overview'))
const TopicExplorer = lazy(() => import('./pages/TopicExplorer'))
const TopicDetail = lazy(() => import('./pages/TopicDetail'))
const Forecast = lazy(() => import('./pages/Forecast'))
const Trends = lazy(() => import('./pages/Trends'))
const About = lazy(() => import('./pages/About'))
const Categories = lazy(() => import('./pages/Categories'))

export default function App() {
  return (
    <Layout>
      <Suspense fallback={<div className="p-8 text-slate2">…</div>}>
        <PageTransition>
        <Routes>
          <Route path="/" element={<Overview />} />
          <Route path="/topics" element={<TopicExplorer />} />
          <Route path="/topics/:id" element={<TopicDetail />} />
          <Route path="/forecast" element={<Forecast />} />
          <Route path="/trends" element={<Trends />} />
          <Route path="/about" element={<About />} />
          <Route path="/categories" element={<Categories />} />
          <Route path="*" element={<NotBuilt />} />
        </Routes>
        </PageTransition>
      </Suspense>
    </Layout>
  )
}
