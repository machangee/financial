import { useState } from 'react'
import { RefreshCw } from 'lucide-react'
import LogoIcon from './LogoIcon'
import { refreshNews } from '../api'

interface NavbarProps {
  onRefreshed?: () => void
}

export default function Navbar({ onRefreshed }: NavbarProps) {
  const [refreshing, setRefreshing] = useState(false)

  const handleRefresh = async () => {
    if (refreshing) return
    setRefreshing(true)
    try {
      await refreshNews()
      onRefreshed?.()
    } catch {
      // Refresh is best-effort: the engine keeps serving the cached corpus.
    } finally {
      setRefreshing(false)
    }
  }

  return (
    <nav className="absolute top-0 left-0 right-0 z-20 px-6 py-5">
      <div className="max-w-[88rem] mx-auto flex items-center justify-between">
        <a href="#" className="flex items-center gap-2.5">
          <LogoIcon className="w-7 h-7 text-black" />
          <span className="text-2xl font-medium tracking-tight text-black">FinSignal</span>
        </a>

        <button
          onClick={handleRefresh}
          disabled={refreshing}
          className="inline-flex items-center gap-2 bg-black text-white text-base font-medium px-7 py-2.5 rounded-full hover:bg-gray-800 transition-colors duration-200 disabled:opacity-60"
        >
          {refreshing && <RefreshCw className="w-4 h-4 animate-spin" />}
          {refreshing ? 'Refreshing…' : 'Refresh Feed'}
        </button>
      </div>
    </nav>
  )
}
