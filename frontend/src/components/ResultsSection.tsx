import { ArrowUpRight, Clock, Loader2, SearchX, Tag } from 'lucide-react'
import type { SearchResponse, Stats } from '../types'

interface ResultsSectionProps {
  response: SearchResponse | null
  searching: boolean
  error: string | null
  stats: Stats | null
  activeCategory: string | null
  onCategoryChange: (category: string | null) => void
}

const QUERY_TYPE_LABEL: Record<string, string> = {
  abstract: 'Abstract query — semantic relevance weighted higher',
  concrete: 'Concrete query — lexical precision weighted higher',
  mixed: 'Mixed query — balanced lexical + semantic weighting',
}

function recencyLabel(hoursAgo: number | null): string {
  if (hoursAgo == null) return 'undated'
  if (hoursAgo < 1) return 'just now'
  if (hoursAgo < 24) return `${Math.round(hoursAgo)}h ago`
  return `${Math.round(hoursAgo / 24)}d ago`
}

export default function ResultsSection({
  response,
  searching,
  error,
  stats,
  activeCategory,
  onCategoryChange,
}: ResultsSectionProps) {
  return (
    <section id="results" className="bg-[#F5F5F5] px-6 py-24">
      <div className="max-w-[88rem] mx-auto">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-12 mb-12 items-start">
          <div>
            <p className="text-black/60 text-sm mb-2">Hybrid retrieval</p>
            <h2
              className="text-black text-4xl md:text-5xl font-medium leading-tight"
              style={{ letterSpacing: '-0.03em' }}
            >
              {response ? (
                <>Results for &ldquo;{response.query}&rdquo;</>
              ) : (
                <>Search the market&rsquo;s pulse.</>
              )}
            </h2>
          </div>
          <div className="text-black/70 text-base leading-relaxed md:pt-10">
            {response ? (
              <>
                <p className="mb-3">{QUERY_TYPE_LABEL[response.query_type]}</p>
                {response.related_terms.length > 0 && (
                  <div className="flex flex-wrap gap-2">
                    {response.related_terms.slice(0, 10).map((term) => (
                      <span
                        key={term}
                        className="inline-flex items-center gap-1 text-sm text-black/60 bg-white px-3 py-1 rounded-full"
                      >
                        <Tag className="w-3 h-3" />
                        {term}
                      </span>
                    ))}
                  </div>
                )}
              </>
            ) : (
              <p>
                Every query is scored twice  once for exact keywords (BM25), once
                for meaning (embeddings)  then fused and boosted by recency.
                {stats && (
                  <>
                    {' '}
                    Currently indexing <span className="text-black font-medium">{stats.articles}</span>{' '}
                    articles from {stats.sources.length} sources.
                  </>
                )}
              </p>
            )}
          </div>
        </div>

        {stats && stats.categories.length > 0 && (
          <div className="flex flex-wrap gap-2 mb-10">
            <button
              onClick={() => onCategoryChange(null)}
              className={`text-sm font-medium px-4 py-1.5 rounded-full transition-colors duration-200 ${
                activeCategory === null
                  ? 'bg-black text-white'
                  : 'bg-white text-black/60 hover:text-black'
              }`}
            >
              All categories
            </button>
            {stats.categories.map((cat) => (
              <button
                key={cat}
                onClick={() => onCategoryChange(activeCategory === cat ? null : cat)}
                className={`text-sm font-medium px-4 py-1.5 rounded-full capitalize transition-colors duration-200 ${
                  activeCategory === cat
                    ? 'bg-black text-white'
                    : 'bg-white text-black/60 hover:text-black'
                }`}
              >
                {cat}
              </button>
            ))}
          </div>
        )}

        {searching && (
          <div className="flex items-center gap-3 text-black/60 py-16 justify-center">
            <Loader2 className="w-5 h-5 animate-spin" />
            <span>Fusing lexical and semantic rankings…</span>
          </div>
        )}

        {error && !searching && (
          <div className="bg-white rounded-2xl p-7 text-black/70">
            Search failed: {error}. Make sure the FastAPI backend is running on
            port 8000.
          </div>
        )}

        {response && !searching && !error && response.results.length === 0 && (
          <div className="flex flex-col items-center gap-3 py-16 text-black/60">
            <SearchX className="w-8 h-8" />
            <p className="max-w-md text-center">
              No relevant coverage found for this query — the engine returns
              nothing rather than noise when confidence is too low.
            </p>
          </div>
        )}

        {response && !searching && response.results.length > 0 && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {response.results.map((r, i) => (
              <a
                key={r.url}
                href={r.url}
                target="_blank"
                rel="noreferrer"
                className={`group rounded-2xl p-7 flex flex-col justify-between min-h-64 transition-colors duration-200 ${
                  i === 0
                    ? 'bg-[#2B2644] text-white hover:bg-[#353052]'
                    : 'bg-white text-black hover:bg-gray-50'
                }`}
              >
                <div>
                  <div
                    className={`flex items-center gap-3 text-sm mb-4 ${
                      i === 0 ? 'text-white/60' : 'text-black/50'
                    }`}
                  >
                    <span className="font-medium">{r.source}</span>
                    <span className="capitalize">{r.category}</span>
                    <span className="inline-flex items-center gap-1">
                      <Clock className="w-3.5 h-3.5" />
                      {recencyLabel(r.hours_ago)}
                    </span>
                  </div>
                  <h3
                    className="text-2xl font-medium leading-snug mb-3"
                    style={{ letterSpacing: '-0.02em' }}
                  >
                    {r.title}
                  </h3>
                  <p
                    className={`text-base leading-relaxed line-clamp-3 ${
                      i === 0 ? 'text-white/60' : 'text-black/60'
                    }`}
                  >
                    {r.text}
                  </p>
                </div>

                <div className="flex items-end justify-between mt-6">
                  <div className={`text-sm ${i === 0 ? 'text-white/60' : 'text-black/50'}`}>
                    <div className="mb-1.5">
                      confidence {(r.score * 100).toFixed(0)}% · semantic{' '}
                      {r.semantic_score.toFixed(2)} · BM25 {r.bm25_score.toFixed(1)}
                    </div>
                    <div
                      className={`h-1 w-40 rounded-full overflow-hidden ${
                        i === 0 ? 'bg-white/20' : 'bg-black/10'
                      }`}
                    >
                      <div
                        className={`h-full rounded-full ${i === 0 ? 'bg-white' : 'bg-black'}`}
                        style={{ width: `${Math.min(100, r.score * 100)}%` }}
                      />
                    </div>
                  </div>
                  <span
                    className={`w-9 h-9 rounded-full flex items-center justify-center transition-colors duration-200 ${
                      i === 0
                        ? 'bg-white/10 group-hover:bg-white/20'
                        : 'bg-black/5 group-hover:bg-black/10'
                    }`}
                  >
                    <ArrowUpRight className={`w-4 h-4 ${i === 0 ? 'text-white' : 'text-black'}`} />
                  </span>
                </div>
              </a>
            ))}
          </div>
        )}
      </div>
    </section>
  )
}
