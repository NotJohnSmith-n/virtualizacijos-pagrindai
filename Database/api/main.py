import os
from pathlib import Path

from fastapi import APIRouter, FastAPI, HTTPException, Query
from sqlalchemy import create_engine, text


def normalize_database_url(url: str) -> str:
    for prefix in ("postgresql://", "postgres://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    return url


engine = create_engine(normalize_database_url(os.environ["DATABASE_URL"]), pool_pre_ping=True)
MEDIA_ROOT = Path(os.environ.get("MEDIA_ROOT", "/data"))

app = FastAPI()
api = APIRouter(prefix="/api")


@api.get("/health")
def health():
    return {"ok": True}


@api.get("/tags")
def tags():
    with engine.connect() as c:
        rows = c.execute(text(
            'SELECT tag_name AS name, is_adult FROM "Tag" ORDER BY tag_name'
        )).mappings().all()
    return [dict(r) for r in rows]


@api.get("/manga")
def manga_list(
    q: str = "",
    tag: str = "",
    adult: bool = False,
    page: int = Query(1, ge=1),
    limit: int = Query(24, ge=1, le=100),
):
    sql = text("""
        SELECT m.manga_surr_id AS id,
               t.title_name AS title,
               m.manga_release_year AS year,
               m.is_completed,
               m.is_adult,
               (SELECT c.cover_location FROM "Cover" c
                 WHERE c.manga_id = m.manga_surr_id AND c.cover_location IS NOT NULL
                 ORDER BY c.volume LIMIT 1) AS cover
        FROM "Manga" m
        LEFT JOIN "Title" t ON t.manga_id = m.manga_surr_id AND t.is_prime
        WHERE (:adult OR NOT COALESCE(m.is_adult, false))
          AND (:q = '' OR EXISTS (
                SELECT 1 FROM "Title" tt
                WHERE tt.manga_id = m.manga_surr_id AND tt.title_name ILIKE '%' || :q || '%'))
          AND (:tag = '' OR EXISTS (
                SELECT 1 FROM "MangaTag" mt JOIN "Tag" g ON g.tag_surr_id = mt.tag_id
                WHERE mt.manga_id = m.manga_surr_id AND g.tag_name = :tag))
        ORDER BY m.manga_surr_id
        LIMIT :limit OFFSET :offset
    """)
    with engine.connect() as c:
        rows = c.execute(sql, {
            "q": q, "tag": tag, "adult": adult,
            "limit": limit, "offset": (page - 1) * limit,
        }).mappings().all()
    return [{**r, "cover": f"/media/{r['cover']}" if r["cover"] else None} for r in rows]


@api.get("/manga/{manga_id}")
def manga_detail(manga_id: int):
    p = {"id": manga_id}
    with engine.connect() as c:
        m = c.execute(text("""
            SELECT manga_surr_id AS id, manga_release_year AS year,
                   manga_description AS description, is_completed, is_adult
            FROM "Manga" WHERE manga_surr_id = :id
        """), p).mappings().first()
        if not m:
            raise HTTPException(404, "Manga not found")

        titles = c.execute(text(
            'SELECT title_name AS name, COALESCE(is_prime, false) AS is_prime '
            'FROM "Title" WHERE manga_id = :id ORDER BY is_prime DESC NULLS LAST'
        ), p).mappings().all()

        tags = c.execute(text(
            'SELECT g.tag_name AS name FROM "MangaTag" mt '
            'JOIN "Tag" g ON g.tag_surr_id = mt.tag_id '
            'WHERE mt.manga_id = :id ORDER BY g.tag_name'
        ), p).mappings().all()

        covers = c.execute(text(
            'SELECT volume, cover_location FROM "Cover" '
            'WHERE manga_id = :id AND cover_location IS NOT NULL ORDER BY volume'
        ), p).mappings().all()

        chapters = c.execute(text("""
            SELECT CAST(c.chapter_number AS float) AS number,
                   c.chapter_title AS title,
                   c.published_at,
                   cs.pages_count
            FROM "Chapter" c
            JOIN "Chapter_Sources" cs ON cs.chapter_id = c.chapter_surr_id
            WHERE c.manga_id = :id AND cs.is_downloaded
            ORDER BY c.chapter_number
        """), p).mappings().all()

    return {
        **m,
        "titles": [dict(t) for t in titles],
        "tags": [t["name"] for t in tags],
        "covers": [{"volume": v["volume"], "url": f"/media/{v['cover_location']}"} for v in covers],
        "chapters": [dict(ch) for ch in chapters],
    }


@api.get("/manga/{manga_id}/chapters/{number}")
def chapter_pages(manga_id: int, number: float):
    with engine.connect() as c:
        location = c.execute(text("""
            SELECT cs.chapter_location
            FROM "Chapter" c
            JOIN "Chapter_Sources" cs ON cs.chapter_id = c.chapter_surr_id
            WHERE c.manga_id = :id AND CAST(c.chapter_number AS float) = :n
              AND cs.is_downloaded AND cs.chapter_location IS NOT NULL
            LIMIT 1
        """), {"id": manga_id, "n": number}).scalar()

    folder = MEDIA_ROOT / location if location else None
    if not folder or not folder.is_dir():
        raise HTTPException(404, "Chapter not found")

    files = sorted(f.name for f in folder.iterdir() if f.is_file())
    return {"pages": [f"/media/{location}/{name}" for name in files]}


app.include_router(api)