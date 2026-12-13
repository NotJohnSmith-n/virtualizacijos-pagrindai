# Mangų biblioteka

Katalogas surenkamas iš „AniList“, o viršeliai ir skyriai atsisiunčiami iš „MangaDex“. Kol ruošiama skaityklė, `app` rodo bandomąjį puslapį.

## Architektūra

```mermaid
flowchart LR
    Browser["Naršyklė"] --> Proxy["proxy (Caddy)"]
    Proxy -->|frontend| App["app"]
    App ---|backend| DB["db (PostgreSQL)"]
    Scraper["scraper"] -->|backend| DB
    Scraper -->|egress| Sources["AniList ir MangaDex"]
    DB --- Pg[("pgdata")]
    Scraper --> Media[("mangadata")]
    Media -->|tik skaityti| App
```

| Servisas | Paskirtis | Tinklai |
| --- | --- | --- |
| `proxy` | Persiunčia naršyklės užklausas į `app`. | `frontend` |
| `app` | Rodo bandomąjį puslapį. | `frontend`, `backend` |
| `db` | Saugo mangų katalogą. | `backend` |
| `scraper` | Importuoja katalogą ir atsisiunčia paveikslėlius. | `backend`, `egress` |

DB prijungta tik prie vidinio `backend` tinklo. `proxy` prie jo neprijungtas, todėl DB nepasiekia.

`pgdata` saugo DB duomenis, o `mangadata` saugo paveikslėlius. Pastarasis tomas prie `app` prijungtas tik skaityti.

## Paleidimas

Reikia „Docker Compose“ ir interneto ryšio. Komandas vykdyti iš projekto aplanko „PowerShell“ aplinkoje.

```powershell
cd Database
Copy-Item .env.example .env
docker compose up -d --build
```

Puslapis atsidaro adresu [http://127.0.0.1:8080](http://127.0.0.1:8080). Jei prievadas užimtas, pakeisti `HTTP_PORT` faile `.env`. „Linux“ ar „macOS“ vietoj `Copy-Item` naudoti `cp`.

`docker compose down` sustabdo projektą ir palieka duomenis tomuose.

## Skaityklės prijungimas

Skaityklė pakeis bandomąjį `app` servisą. Jai reikia klausytis `0.0.0.0:8080`, išlaikyti abu tinklus ir prijungti `mangadata:/data:ro`. Pakeitus atvaizdą, reikia pritaikyti `healthcheck`. Ryšiui su DB galima naudoti `DATABASE_URL` iš `.env`.

## Darbų pasidalijimas

- Marius: duomenų bazė ir importas.
- Paulius: katalogo sąsaja ir skaityklė.
- Gedvinas: infrastruktūra.
