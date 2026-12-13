from Database_creation import *


MANGADEX_API = "https://api.mangadex.org"
MANGADEX_SITE = "https://mangadex.org"
# MangaDex prašo nesuklastoto User-Agent; be jo užklausos gali būti blokuojamos
USER_AGENT = "virtualizacijos-pagrindai-scraper/1.0"
# MangaDex pagal nutylėjimą slepia dalį turinio, todėl prašome visų reitingų
CONTENT_RATINGS = ["safe", "suggestive", "erotica", "pornographic"]
# MangaDex leidžia ~5 užklausas per sekundę
REQUEST_DELAY = 0.25


def mangadex_client():
    return httpx.Client(timeout=30, headers={"User-Agent": USER_AGENT}, follow_redirects=True)


def get_mangadex_source_id(session):
    return session.execute(
        text("""SELECT source_surr_id FROM "Source" WHERE source_name = 'mangadex'""")
    ).scalar_one()


def get_titles_to_search():
    """Visi kiekvienos mangos pavadinimai, pagrindinis (is_prime) pirmas.
    Anksčiau buvo imamas tik angliškas, todėl mangos be jo nebuvo randamos."""
    query = text(
        'SELECT m.manga_surr_id, m.anilist_id, t.title_name '
        'FROM "Manga" m '
        'INNER JOIN "Title" t ON m.manga_surr_id = t.manga_id '
        'WHERE t.title_name IS NOT NULL '
        'ORDER BY m.manga_surr_id, t.is_prime DESC NULLS LAST, t.title_surr_id'
    )
    with Session(engine) as session:
        rows = session.execute(query).mappings().all()
        mangadex_source_id = get_mangadex_source_id(session)

    mangas = {}
    for row in rows:
        manga = mangas.setdefault(
            row["manga_surr_id"], {"anilist_id": str(row["anilist_id"]), "titles": []}
        )
        manga["titles"].append(row["title_name"])
    return mangas, mangadex_source_id


def find_mangadex_id(client, title, anilist_id):
    """Ieško MangaDex pagal pavadinimą ir grąžina tą ID, kurio links.al sutampa su AniList ID."""
    response = client.get(
        f"{MANGADEX_API}/manga",
        params={
            "title": title,
            "limit": 25,
            "contentRating[]": CONTENT_RATINGS,
            "order[relevance]": "desc",
        },
    )
    response.raise_for_status()

    for manga in response.json().get("data", []):
        links = manga["attributes"].get("links") or {}
        if str(links.get("al", "")) == anilist_id:
            return manga["id"]
    return None


def get_mangadex_manga_id():
    mangas, mangadex_source_id = get_titles_to_search()
    results = []

    with mangadex_client() as client:
        for manga_id, manga in mangas.items():
            # Nustatoma iš naujo kiekvienai mangai, kad neliktų ankstesnės mangos ID
            mangadex_id = None

            for title in manga["titles"]:
                try:
                    mangadex_id = find_mangadex_id(client, title, manga["anilist_id"])
                except httpx.HTTPError as e:
                    print(f"Request failed for '{title}': {e}")
                time.sleep(REQUEST_DELAY)
                if mangadex_id:
                    break

            print(f"{manga['titles'][0]} -> {mangadex_id or 'No match found'}")

            results.append({
                "manga_id": manga_id,
                "src_id": mangadex_source_id,
                "manga_src_id": mangadex_id,
                "last_synced_at": datetime.now(timezone.utc),
                "manga_link": f"{MANGADEX_SITE}/title/{mangadex_id}" if mangadex_id else None,
            })

    return results


def deliver_manga_sources():
    data = get_mangadex_manga_id()

    if not data:
        print("No MangaDex matches to upload.")
        return

    data = [row for row in data if row["manga_src_id"] is not None]

    if not data:
        print("No verified MangaDex matches to upload.")
        return

    stmt = insert(MangaSources).values(data)
    stmt = stmt.on_conflict_do_update(
        index_elements=["manga_id", "src_id"],
        set_={
            "manga_src_id": stmt.excluded.manga_src_id,
            "manga_link": stmt.excluded.manga_link,
            "last_synced_at": stmt.excluded.last_synced_at,
        },
    )

    with Session(engine) as session:
        session.execute(stmt)
        session.commit()

    print(f"Processed {len(data)} records.")
