import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { getManga, getPages } from '../api'
import FadeImg from '../components/FadeImg'

export default function Reader() {
  const { id = '', number = '' } = useParams()
  const [pages, setPages] = useState<string[]>([])
  const [numbers, setNumbers] = useState<number[]>([])

  useEffect(() => {
    setPages([])
    getPages(id, number).then(r => setPages(r.pages)).catch(console.error)
    getManga(id).then(m => setNumbers(m.chapters.map(c => c.number))).catch(console.error)
    window.scrollTo(0, 0)
  }, [id, number])

  const i = numbers.indexOf(Number(number))
  const prev = i > 0 ? numbers[i - 1] : undefined
  const next = i >= 0 ? numbers[i + 1] : undefined

  const nav = (
    <div className="pager">
      {prev !== undefined ? <Link className="btn" to={`/read/${id}/${prev}`}>← Prev</Link> : <span />}
      <Link className="btn" to={`/manga/${id}`}>Chapter list</Link>
      {next !== undefined ? <Link className="btn" to={`/read/${id}/${next}`}>Next →</Link> : <span />}
    </div>
  )

  return (
    <div className="reader">
      {nav}
      {pages.map(src => <FadeImg key={src} src={src} alt="" loading="lazy" />)}
      {nav}
    </div>
  )
}