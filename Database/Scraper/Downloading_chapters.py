"""Viršelių ir skyrių parsisiuntimas iš MangaDex.

Pildo lenteles Cover, Chapter ir Chapter_Sources, o paveikslėlius deda į MEDIA_ROOT
(docker-compose jis prijungtas kaip volume). Duomenų bazėje saugomas kelias,
santykinis MEDIA_ROOT atžvilgiu, todėl volume galima prijungti ir kitur.

Kiek siųsti, nustato aplinkos kintamieji:
    MEDIA_ROOT          kur dėti failus (numatyta /data)
    DOWNLOAD_MANGAS     kelioms mangoms (numatyta 3)
    DOWNLOAD_CHAPTERS   kiek skyrių kiekvienai mangai (numatyta 2)
    DOWNLOAD_COVERS     kiek viršelių kiekvienai mangai (numatyta 1)
    CHAPTER_LANGUAGE    vertimo kalba (numatyta en)
    DATA_SAVER          1 = suspausti puslapiai, 0 = originalai (numatyta 1)
"""
from pathlib import Path

from Database_creation import *
from Uploading_from_mangadex import (
    MANGADEX_API,
    MANGADEX_SITE,
    CONTENT_RATINGS,
    REQUEST_DELAY,
    mangadex_client,
    get_mangadex_source_id,
)

MEDIA_ROOT = Path(os.environ.get("MEDIA_ROOT", "/data"))
DOWNLOAD_MANGAS = int(os.environ.get("DOWNLOAD_MANGAS", "3"))
DOWNLOAD_CHAPTERS = int(os.environ.get("DOWNLOAD_CHAPTERS", "2"))
DOWNLOAD_COVERS = int(os.environ.get("DOWNLOAD_COVERS", "1"))
CHAPTER_LANGUAGE = os.environ.get("CHAPTER_LANGUAGE", "en")
DATA_SAVER = os.environ.get("DATA_SAVER", "1") == "1"

COVERS_URL = "https://uploads.mangadex.org/covers"
# /at-home/server leidžia ~40 užklausų per minutę
AT_HOME_DELAY = 1.6
NO_VOLUME = "none"


def get_mangas_to_download(session, source_id):
    """Mangos, kurioms MangaDex ID jau rastas (Manga_Sources)."""
    query = text(
        'SELECT ms.manga_id, ms.manga_src_id '
        'FROM "Manga_Sources" ms '
        'WHERE ms.src_id = :src AND ms.manga_src_id IS NOT NULL '
        'ORDER BY ms.manga_id '
        'LIMIT :limit'
    )
    return session.execute(query, {"src": source_id, "limit": DOWNLOAD_MANGAS}).mappings().all()


def download_file(client, url, destination: Path):
    """Siunčia į laikiną failą ir tik pabaigoje pervadina, kad nutrūkęs
    siuntimas nepaliktų pusinio failo."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    tmp = destination.with_name(destination.name + ".part")
    with client.stream("GET", url) as response:
        response.raise_for_status()
        with open(tmp, "wb") as f:
            for chunk in response.iter_bytes():
                f.write(chunk)
    tmp.replace(destination)


def relative(path: Path) -> str:
    return path.relative_to(MEDIA_ROOT).as_posix()


# ---------- Cover ----------

def fetch_covers(client, mangadex_id):
    response = client.get(
        f"{MANGADEX_API}/cover",
        params={"manga[]": mangadex_id, "limit": 100, "order[volume]": "asc"},
    )
    response.raise_for_status()

    covers = {}
    for cover in response.json().get("data", []):
        volume = cover["attributes"].get("volume") or NO_VOLUME
        # Tas pats tomas gali turėti kelis viršelius (skirtingos kalbos);
        # PK yra (manga_id, src_id, volume), todėl paliekamas pirmasis
        covers.setdefault(volume, cover)
    return list(covers.items())


def deliver_covers():
    with Session(engine) as session:
        source_id = get_mangadex_source_id(session)
        mangas = get_mangas_to_download(session, source_id)

    with mangadex_client() as client:
        for manga in mangas:
            try:
                covers = fetch_covers(client, manga["manga_src_id"])
            except httpx.HTTPError as e:
                print(f"Could not list covers for manga {manga['manga_id']}: {e}")
                continue
            time.sleep(REQUEST_DELAY)

            rows = []
            for volume, cover in covers[:DOWNLOAD_COVERS]:
                file_name = cover["attributes"]["fileName"]
                link = f"{COVERS_URL}/{manga['manga_src_id']}/{file_name}"
                destination = MEDIA_ROOT / "covers" / str(manga["manga_id"]) / f"{volume}{Path(file_name).suffix}"
                location = None
                try:
                    if not destination.exists():
                        download_file(client, link, destination)
                    location = relative(destination)
                except (httpx.HTTPError, OSError) as e:
                    print(f"Could not download cover {link}: {e}")

                rows.append({
                    "manga_id": manga["manga_id"],
                    "src_id": source_id,
                    "volume": volume,
                    "cover_src_id": cover["id"],
                    "cover_location": location,
                    "cover_link": link,
                })

            if not rows:
                continue

            stmt = insert(Cover).values(rows)
            stmt = stmt.on_conflict_do_update(
                index_elements=["manga_id", "src_id", "volume"],
                set_={
                    "cover_src_id": stmt.excluded.cover_src_id,
                    "cover_location": func.coalesce(stmt.excluded.cover_location, Cover.cover_location),
                    "cover_link": stmt.excluded.cover_link,
                },
            )
            with Session(engine) as session, session.begin():
                session.execute(stmt)
            print(f"Manga {manga['manga_id']}: {len(rows)} cover(s) saved.")


# ---------- Chapter ir Chapter_Sources ----------

def parse_chapter_number(value):
    try:
        return round(float(value), 2)
    except (TypeError, ValueError):
        return None


def format_chapter_number(number):
    return f"{number:g}"


def fetch_chapters(client, mangadex_id):
    """Pirmi DOWNLOAD_CHAPTERS skyriai, kuriuos galima parsisiųsti iš MangaDex.
    Skyriai su externalUrl (pvz. MangaPlus) MangaDex puslapių neturi, todėl praleidžiami."""
    response = client.get(
        f"{MANGADEX_API}/manga/{mangadex_id}/feed",
        params={
            "translatedLanguage[]": [CHAPTER_LANGUAGE],
            "order[chapter]": "asc",
            "limit": 100,
            "contentRating[]": CONTENT_RATINGS,
            "includeEmptyPages": 0,
            "includeExternalUrl": 0,
            "includeFuturePublishAt": 0,
        },
    )
    response.raise_for_status()

    chapters = {}
    for chapter in response.json().get("data", []):
        attributes = chapter["attributes"]
        number = parse_chapter_number(attributes.get("chapter"))
        if number is None or attributes.get("externalUrl") or not attributes.get("pages"):
            continue
        # Tas pats skyrius gali būti įkeltas kelių grupių; Chapter turi UNIQUE(manga_id, chapter_number)
        chapters.setdefault(number, chapter)
        if len(chapters) >= DOWNLOAD_CHAPTERS:
            break
    return list(chapters.items())


def is_already_downloaded(session, source_id, chapter_src_id):
    return bool(session.execute(
        select(ChapterSources.is_downloaded).where(
            ChapterSources.src_id == source_id,
            ChapterSources.chapter_src_id == chapter_src_id,
        )
    ).scalar())


def upsert_chapter(session, manga_id, number, attributes):
    stmt = insert(Chapter).values(
        manga_id=manga_id,
        chapter_number=number,
        published_at=attributes.get("publishAt"),
        chapter_title=attributes.get("title") or None,
    )
    stmt = stmt.on_conflict_do_update(
        constraint="uq_manga_chapter_number",
        set_={
            "published_at": stmt.excluded.published_at,
            "chapter_title": stmt.excluded.chapter_title,
        },
    ).returning(Chapter.chapter_surr_id)
    return session.execute(stmt).scalar_one()


def download_pages(client, chapter_src_id, folder: Path):
    """Grąžina parsiųstų puslapių skaičių. Išmeta klaidą, jei bent vienas nepavyko."""
    response = client.get(f"{MANGADEX_API}/at-home/server/{chapter_src_id}")
    response.raise_for_status()
    server = response.json()
    base_url = server["baseUrl"]
    chapter_hash = server["chapter"]["hash"]
    quality, files = ("data-saver", server["chapter"]["dataSaver"]) if DATA_SAVER \
        else ("data", server["chapter"]["data"])

    for index, file_name in enumerate(files, start=1):
        destination = folder / f"{index:03d}{Path(file_name).suffix}"
        if destination.exists():
            continue
        download_file(client, f"{base_url}/{quality}/{chapter_hash}/{file_name}", destination)
        time.sleep(0.1)
    return len(files)


def deliver_chapters():
    with Session(engine) as session:
        source_id = get_mangadex_source_id(session)
        mangas = get_mangas_to_download(session, source_id)

    with mangadex_client() as client:
        for manga in mangas:
            try:
                chapters = fetch_chapters(client, manga["manga_src_id"])
            except httpx.HTTPError as e:
                print(f"Could not list chapters for manga {manga['manga_id']}: {e}")
                continue
            time.sleep(REQUEST_DELAY)

            if not chapters:
                print(f"Manga {manga['manga_id']}: no downloadable '{CHAPTER_LANGUAGE}' chapters on MangaDex.")
                continue

            for number, chapter in chapters:
                chapter_src_id = chapter["id"]
                attributes = chapter["attributes"]
                folder = MEDIA_ROOT / "chapters" / str(manga["manga_id"]) / format_chapter_number(number)

                with Session(engine) as session, session.begin():
                    chapter_id = upsert_chapter(session, manga["manga_id"], number, attributes)
                    if is_already_downloaded(session, source_id, chapter_src_id):
                        print(f"Manga {manga['manga_id']} chapter {format_chapter_number(number)}: already downloaded.")
                        continue

                pages_count = attributes.get("pages")
                downloaded = False
                try:
                    pages_count = download_pages(client, chapter_src_id, folder)
                    downloaded = True
                except (httpx.HTTPError, OSError, KeyError) as e:
                    print(f"Could not download chapter {chapter_src_id}: {e}")
                time.sleep(AT_HOME_DELAY)

                stmt = insert(ChapterSources).values(
                    chapter_id=chapter_id,
                    src_id=source_id,
                    chapter_src_id=chapter_src_id,
                    chapter_location=relative(folder) if downloaded else None,
                    chapter_link=f"{MANGADEX_SITE}/chapter/{chapter_src_id}",
                    pages_count=pages_count,
                    is_downloaded=downloaded,
                )
                stmt = stmt.on_conflict_do_update(
                    index_elements=["chapter_id", "src_id"],
                    set_={
                        "chapter_src_id": stmt.excluded.chapter_src_id,
                        "chapter_location": stmt.excluded.chapter_location,
                        "chapter_link": stmt.excluded.chapter_link,
                        "pages_count": stmt.excluded.pages_count,
                        "is_downloaded": stmt.excluded.is_downloaded,
                    },
                )
                with Session(engine) as session, session.begin():
                    session.execute(stmt)

                status = f"{pages_count} pages" if downloaded else "failed"
                print(f"Manga {manga['manga_id']} chapter {format_chapter_number(number)}: {status}.")
