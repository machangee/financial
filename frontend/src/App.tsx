import { useCallback, useEffect, useRef, useState } from 'react'
import Navbar from './components/Navbar'
import HeroSection from './components/HeroSection'
import ResultsSection from './components/ResultsSection'
import InfoSection from './components/InfoSection'
import BackedBySection from './components/BackedBySection'
import UseCasesSection from './components/UseCasesSection'
import LogoIcon from './components/LogoIcon'
import { getStats, searchNews } from './api'
import type { SearchResponse, Stats } from './types'

export default function App() {
  const [response, setResponse] = useState<SearchResponse | null>(null)
  const [searching, setSearching] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [stats, setStats] = useState<Stats | null>(null)
  const [category, setCategory] = useState<string | null>(null)
  const lastQuery = useRef<string>('')

  const loadStats = useCallback(() => {
    getStats()
      .then(setStats)
      .catch(() => setStats(null))
  }, [])

  useEffect(() => {
    loadStats()
  }, [loadStats])

  const runSearch = useCallback(
    async (query: string, categoryFilter: string | null) => {
      lastQuery.current = query
      setSearching(true)
      setError(null)
      document.getElementById('results')?.scrollIntoView({ behavior: 'smooth' })
      try {
        const resp = await searchNews(query, {
          k: 12,
          categories: categoryFilter ? [categoryFilter] : undefined,
        })
        setResponse(resp)
      } catch (e) {
        setError(e instanceof Error ? e.message : String(e))
      } finally {
        setSearching(false)
      }
    },
    [],
  )

  const handleSearch = useCallback(
    (query: string) => void runSearch(query, category),
    [runSearch, category],
  )

  const handleCategoryChange = useCallback(
    (next: string | null) => {
      setCategory(next)
      if (lastQuery.current) void runSearch(lastQuery.current, next)
    },
    [runSearch],
  )

  const scrollToTop = useCallback(() => {
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }, [])

  return (
    <div className="flex flex-col bg-[#F5F5F5]">
      <div className="h-screen flex flex-col overflow-hidden">
        <Navbar onRefreshed={loadStats} />
        <HeroSection onSearch={handleSearch} searching={searching} />
      </div>

      <ResultsSection
        response={response}
        searching={searching}
        error={error}
        stats={stats}
        activeCategory={category}
        onCategoryChange={handleCategoryChange}
      />
      <InfoSection onDiscover={scrollToTop} />
      <BackedBySection />
      <UseCasesSection onKnowMore={scrollToTop} />

      <footer className="bg-[#F5F5F5] px-6 py-12">
        <div className="max-w-[88rem] mx-auto flex flex-col md:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2.5">
            <LogoIcon className="w-5 h-5 text-black" />
            <span className="text-lg font-medium tracking-tight text-black">FinSignal</span>
            <span className="text-black/50 text-sm ml-2">
              Financial News Search &amp; Insight Engine
            </span>
          </div>
          <p className="text-black/50 text-sm">
            Hybrid BM25 + semantic retrieval · FastAPI · React · SQLite
          </p>
        </div>
      </footer>
    </div>
  )
}
