export interface SearchResult {
  title: string
  text: string
  source: string
  url: string
  category: string
  published: string
  hours_ago: number | null
  score: number
  semantic_score: number
  bm25_score: number
}

export interface SearchResponse {
  query: string
  query_type: 'abstract' | 'concrete' | 'mixed'
  expanded_query: string
  related_terms: string[]
  total: number
  results: SearchResult[]
}

export interface Stats {
  articles: number
  sources: string[]
  categories: string[]
  last_fetched: string | null
  semantic_backend: string
}
