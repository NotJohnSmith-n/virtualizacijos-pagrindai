import { useEffect, useState, type CSSProperties } from 'react'
import { Link } from 'react-router-dom'
import { getMangaList, getTags, type MangaCard } from '../api'
import FadeImg from '../components/FadeImg'

export default function Library() {
  const [q, setQ] = useState('')
  const [tag, setTag] = useState('')
  const [page, setPage] = useState(1)
  const [tags, setTags] = useState<string[]>([])
  const [items, setItems] = useState<MangaCard[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    getTags().then(t => setTags(t.map(x => x.name))).catch(console.error)
  }, [])

  useEffect(() => {
    setLoading(true)
    let stale = false
    const t = setTimeout(() => {
      getMangaList(q, tag, page)
        .then(r => { if (!stale) setItems(r) })
        .catch(console.error)
        .finally(() => { if (!stale) setLoading(false) })
    }, 250)
    return () => { stale = true; clearTimeout(t) }
  }, [q, tag, page])

  return (
    <>
      <div className="filters">
        <input
          placeholder="Search titles..."
          value={q}
          onChange={e => { setQ(e.target.value); setPage(1) }}
        />
        <select value={tag} onChange={e => { setTag(e.target.value); setPage(1) }}>
          <option value="">All tags</option>
          {tags.map(t => <option key={t}>{t}</option>)}
        </select>
      </div>

      <div className={`grid${loading ? ' loading' : ''}`}>
        {loading && items.length === 0
          ? Array.from({ length: 12 }, (_, i) => (
              <div key={i} className="card skeleton">
                <div className="thumb" />
                <span className="title" />
              </div>
            ))
          : items.map((m, i) => (
              <Link
                key={m.id}
                to={`/manga/${m.id}`}
                className="card"
                style={{ '--i': i } as CSSProperties}
              >
                <div className="thumb">
                  {m.cover ? <FadeImg src={m.cover} alt="" loading="lazy" /> : <div className="noimg">No cover</div>}
                </div>
                <span className="title">{m.title ?? `Manga ${m.id}`}</span>
              </Link>
            ))}
      </div>

      {!loading && items.length === 0 && <p className="empty">Nothing found.</p>}

      <div className="pager">
        <button disabled={page === 1} onClick={() => setPage(p => p - 1)}>← Prev</button>
        <span className="muted">Page {page}</span>
        <button disabled={items.length < 24} onClick={() => setPage(p => p + 1)}>Next →</button>
      </div>
    </>
  )
}