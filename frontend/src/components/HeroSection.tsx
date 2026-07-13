import { useState } from 'react'
import type { FormEvent } from 'react'
import { ArrowRight, Search } from 'lucide-react'
import BrandMarquee from './BrandMarquee'

const HERO_VIDEO =
  'https://d8j0ntlcm91z4.cloudfront.net/user_38xzZboKViGWJOttwIXH07lWA1P/hf_20260423_161253_c72b1869-400f-45ed-ac0c-52f68c2ed5bd.mp4'

const QUICK_QUERIES = [
  'Fed rate decision impact',
  'tech earnings this week',
  'oil price outlook',
  'AI chip demand',
]

interface HeroSectionProps {
  onSearch: (query: string) => void
  searching: boolean
}

export default function HeroSection({ onSearch, searching }: HeroSectionProps) {
  const [query, setQuery] = useState('')

  const submit = (e: FormEvent) => {
    e.preventDefault()
    if (query.trim()) onSearch(query.trim())
  }

  return (
    <div className="flex-1 px-6 pt-20 pb-6 flex items-end">
      <div
        className="relative w-full max-w-[88rem] mx-auto rounded-2xl overflow-hidden"
        style={{ height: 'calc(100vh - 96px)' }}
      >
        {/* Gradient fallback shown while (or if) the video loads */}
        <div className="absolute inset-0 bg-gradient-to-br from-[#e8e4f5] via-[#f3efe6] to-[#dfe9e4]" />
        <video
          className="absolute inset-0 w-full h-full object-cover"
          src={HERO_VIDEO}
          autoPlay
          muted
          loop
          playsInline
        />

        <div className="relative z-10 flex flex-col items-start justify-start h-full p-12 pt-36">
          <h1
            className="text-black text-5xl md:text-6xl font-medium leading-tight max-w-xl mb-4"
            style={{ letterSpacing: '-0.04em' }}
          >
            Your Markets,
            <br />
            Decoded
          </h1>
          <p
            className="text-black/70 text-base md:text-lg max-w-md mb-8 leading-relaxed"
            style={{ fontFamily: "'Inter', ui-sans-serif, system-ui, sans-serif" }}
          >
            A hybrid financial news engine that blends keyword precision with
            semantic understanding  so the story you need finds you first.
          </p>

          <form onSubmit={submit} className="w-full max-w-lg">
            <div className="flex items-center gap-3 bg-white/85 backdrop-blur rounded-full pl-6 pr-2 py-2 shadow-sm">
              <Search className="w-5 h-5 text-black/50 shrink-0" />
              <input
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search financial news  earnings, rate hikes, oil…"
                className="flex-1 bg-transparent text-black text-base placeholder:text-black/40 outline-none py-1.5"
              />
              <button
                type="submit"
                disabled={searching}
                aria-label="Search"
                className="inline-flex items-center gap-3 bg-black text-white text-base font-medium rounded-full hover:bg-gray-800 transition-colors duration-200 p-3 disabled:opacity-60"
              >
                <ArrowRight className={`w-5 h-5 ${searching ? 'animate-pulse' : ''}`} />
              </button>
            </div>
          </form>

          <div className="flex flex-wrap gap-2 mt-4">
            {QUICK_QUERIES.map((q) => (
              <button
                key={q}
                onClick={() => {
                  setQuery(q)
                  onSearch(q)
                }}
                className="text-sm text-black/70 bg-white/60 backdrop-blur px-4 py-1.5 rounded-full hover:bg-white hover:text-black transition-colors duration-200"
              >
                {q}
              </button>
            ))}
          </div>

          <BrandMarquee />
        </div>
      </div>
    </div>
  )
}
