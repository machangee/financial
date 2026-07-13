import type { SearchResponse, Stats } from './types'

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const resp = await fetch(url, init)
  if (!resp.ok) {
    const detail = await resp.text().catch(() => '')
    throw new Error(`Request failed (${resp.status}): ${detail}`)
  }
  return resp.json() as Promise<T>
}

export function searchNews(
  query: string,
  opts: { k?: number; categories?: string[]; maxHours?: number | null } = {},
): Promise<SearchResponse> {
  const params = new URLSearchParams({ q: query, k: String(opts.k ?? 10) })
  if (opts.categories?.length) params.set('categories', opts.categories.join(','))
  if (opts.maxHours != null) params.set('max_hours', String(opts.maxHours))
  return request<SearchResponse>(`/api/search?${params.toString()}`)
}

export function getStats(): Promise<Stats> {
  return request<Stats>('/api/stats')
}

export function refreshNews(): Promise<{ added: number; documents: number }> {
  return request('/api/refresh', { method: 'POST' })
}
