# Mangų biblioteka

Katalogas surenkamas iš „AniList“, o viršeliai ir skyriai atsisiunčiami iš „MangaDex“. Duomenis pateikia `api`, o naršyklėje juos rodo React svetainė su biblioteka, paieška ir skaitykla.

## Architektūra

```mermaid
flowchart LR
    Browser["Naršyklė"] --> Proxy["proxy (Caddy + React)"]
    Proxy -->|"/api"| Api["api (FastAPI)"]
    Api ---|backend| DB["db (PostgreSQL)"]
    Scraper["scraper"] -->|backend| DB
    Scraper -->|egress| Sources["AniList ir MangaDex"]
    DB --- Pg[("pgdata")]
    Scraper --> Media[("mangadata")]
    Media -->|tik skaityti| Api
    Media -->|"/media, tik skaityti"| Proxy
```

| Servisas | Paskirtis | Tinklai |
| --- | --- | --- |
| `proxy` | Aptarnauja React svetainę, `/api` perduoda `api`, o `/media` aptarnauja iš `mangadata`. | `frontend` |
| `api` | Skaito DB ir grąžina JSON (mangų sąrašas, mangos informacija, skyrių puslapiai). | `frontend`, `backend` |
| `db` | Saugo mangų katalogą. | `backend` |
| `scraper` | Importuoja katalogą ir atsisiunčia paveikslėlius. | `backend`, `egress` |

DB prijungta tik prie vidinio `backend` tinklo. `proxy` prie jo neprijungtas, todėl DB nepasiekia.

`pgdata` saugo DB duomenis, o `mangadata` saugo paveikslėlius. Pastarasis tomas prie `api` ir `proxy` prijungtas tik skaityti.

## Paleidimas

Reikia „Docker Compose“ ir interneto ryšio. Komandas vykdyti „PowerShell“ aplinkoje.

```powershell
cd Database
Copy-Item .env.example .env
docker compose up -d --build
```

Prieš paleidžiant, faile `.env` pakeisti `POSTGRES_PASSWORD` ir tą patį slaptažodį įrašyti į `DATABASE_URL`.

Duomenų rinkimą galima stebėti komanda `docker compose logs -f scraper`. Kol `scraper` nebaigė darbo, duomenų gali trūkti.

Puslapis atsidaro adresu [http://127.0.0.1:8080](http://127.0.0.1:8080). Jei prievadas užimtas, pakeisti `HTTP_PORT` faile `.env`. „Linux“ ar „macOS“ vietoj `Copy-Item` naudoti `cp`.

Kiek mangų, skyrių ir viršelių parsiųsti, nustato `DOWNLOAD_MANGAS`, `DOWNLOAD_CHAPTERS` ir `DOWNLOAD_COVERS`. Pakeitus, duomenų rinkimą galima paleisti iš naujo: `docker compose run --rm scraper`.

`docker compose down` sustabdo projektą ir palieka duomenis tomuose. `docker compose down -v` ištrina ir duomenis.

## Sąsajos kūrimas

Kai Docker paslaugos veikia:

```powershell
cd frontend
npm install
npm run dev
```

Svetainė bus adresu [http://localhost:5173](http://localhost:5173), o `/api` ir `/media` užklausos nukreipiamos į `localhost:8080`. Baigus pakeitimus: `docker compose up -d --build proxy`.

## Darbų pasidalijimas

- Marius: duomenų bazė ir importas.
- Paulius: katalogo sąsaja ir skaitykla.
- Gedvinas: infrastruktūra.