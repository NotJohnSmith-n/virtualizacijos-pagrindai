export type MangaCard = {
  id: number; title: string | null; year: number | null
  is_completed: boolean | null; is_adult: boolean | null; cover: string | null
}
export type Chapter = {
  number: number; title: string | null; published_at: string | null; pages_count: number | null
}
export type MangaDetail = {
  id: number; year: number | null; description: string | null
  is_completed: boolean | null; is_adult: boolean | null
  titles: { name: string; is_prime: boolean }[]
  tags: string[]
  covers: { volume: string; url: string }[]
  chapters: Chapter[]
}

async function get<T>(url: string): Promise<T> {
  const r = await fetch(url)
  if (!r.ok) throw new Error(String(r.status))
  return r.json()
}

export const getTags = () => get<{ name: string; is_adult: boolean | null }[]>('/api/tags')
export const getMangaList = (q: string, tag: string, page: number) =>
  get<MangaCard[]>(`/api/manga?${new URLSearchParams({ q, tag, page: String(page) })}`)
export const getManga = (id: string) => get<MangaDetail>(`/api/manga/${id}`)
export const getPages = (id: string, n: string) =>
  get<{ pages: string[] }>(`/api/manga/${id}/chapters/${n}`)