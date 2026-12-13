import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { getManga, type MangaDetail } from '../api'
import FadeImg from '../components/FadeImg'

export default function MangaPage() {
  const { id = '' } = useParams()
  const [m, setM] = useState<MangaDetail | null>(null)

  useEffect(() => { getManga(id).then(setM).catch(console.error) }, [id])
  if (!m) return <p className="muted">Loading...</p>

  const title = m.titles.find(t => t.is_prime)?.name ?? m.titles[0]?.name ?? `Manga ${m.id}`
  const description = (m.description ?? '').replace(/<br\s*\/?>/gi, '\n').replace(/<[^>]+>/g, '')
  const first = m.chapters[0]

  return (
    <div className="detail">
      {m.covers[0]
        ? <FadeImg className="cover" src={m.covers[0].url} alt="" />
        : <div className="cover noimg">No cover</div>}
      <div>
        <h1>{title}</h1>
        <div className="meta">
          <span className={`badge ${m.is_completed ? 'done' : 'ongoing'}`}>
            {m.is_completed ? 'Completed' : 'Ongoing'}
          </span>
          {m.year && <span className="muted">{m.year}</span>}
        </div>
        <div className="chips">{m.tags.map(t => <span key={t} className="chip">{t}</span>)}</div>
        <p className="desc">{description}</p>

        {first && (
          <Link className="btn primary" to={`/read/${m.id}/${first.number}`}>Start reading</Link>
        )}

        <h2>Chapters</h2>
        {m.chapters.length === 0 && <p className="muted">No downloaded chapters.</p>}
        <ul className="chapters">
          {m.chapters.map(c => (
            <li key={c.number}>
              <Link to={`/read/${m.id}/${c.number}`}>
                <span>Chapter {c.number}{c.title ? ` – ${c.title}` : ''}</span>
                <span className="muted">{c.pages_count ?? '?'} pages</span>
              </Link>
            </li>
          ))}
        </ul>
      </div>
    </div>
  )
}