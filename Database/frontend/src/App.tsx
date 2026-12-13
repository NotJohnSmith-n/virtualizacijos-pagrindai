import { Link, Route, Routes, useLocation } from 'react-router-dom'
import Library from './pages/Library'
import MangaPage from './pages/MangaPage'
import Reader from './pages/Reader'

export default function App() {
  const { pathname } = useLocation()
  return (
    <>
      <header className="bar">
        <Link to="/" className="logo">Kietų Biču<span> MangaLibrary</span></Link>
      </header>
      <main key={pathname} className="page">
        <Routes>
          <Route path="/" element={<Library />} />
          <Route path="/manga/:id" element={<MangaPage />} />
          <Route path="/read/:id/:number" element={<Reader />} />
        </Routes>
      </main>
    </>
  )
}