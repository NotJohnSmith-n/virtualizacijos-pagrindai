# Savarankiškai talpinama mangų biblioteka

Projektas surenka mangų katalogą iš „AniList“, susieja įrašus su „MangaDex“ ir atsisiunčia pasirinktus viršelius bei skyrius. Metaduomenys laikomi „PostgreSQL“, o paveikslėliai saugomi atskirame Docker tome. Kol grupės skaityklė rengiama, `app` servisas pateikia bandomąjį puslapį, skirtą infrastruktūrai pademonstruoti.

## Architektūra

```mermaid
flowchart LR
    Browser["Naršyklė · 127.0.0.1:8080"] --> Proxy["proxy · Caddy"]
    Proxy -->|frontend · HTTP| App["app · 8080"]
    App ---|backend · TCP 5432| DB["db · PostgreSQL"]
    Scraper["scraper · Python"] -->|backend · SQL| DB
    Scraper -->|egress · HTTPS| Sources["AniList ir MangaDex"]
    DB --- Pg[("pgdata")]
    Scraper --> Media[("mangadata")]
    Media -->|tik skaityti| App
```

| Servisas | Paskirtis | Tinklai |
| --- | --- | --- |
| `proxy` | „Caddy“ persiunčia naršyklės užklausas į `app:8080`. Tik jis skelbia prievadą į kompiuterį. | `frontend` |
| `app` | Bandomasis HTTP puslapis. Servisas pasiekia DB ir gali skaityti failus iš `/data`. | `frontend`, `backend` |
| `db` | „PostgreSQL 18“ saugo katalogą. `scraper` startuoja, kai DB pradeda priimti TCP ryšius. | `backend` |
| `scraper` | Iš Dockerfile sukuriamas „Python“ atvaizdas. Servisas įvykdo duomenų surinkimą ir baigęs sustoja. | `backend`, `egress` |

`backend` yra vidinis tinklas. `proxy` neprijungtas prie jo ir negali jungtis prie DB. `egress` suteikia `scraper` išėjimą į išorines API.

- `pgdata` – DB duomenys. Prijungiamas `db` konteineryje prie `/var/lib/postgresql`.
- `mangadata` – viršeliai ir skyrių puslapiai. Prijungiamas prie `/data`. `scraper` čia rašo, `app` turi skaitymo prieigą.

## Paleidimas

Reikia „Docker“ su „Compose“ ir interneto ryšio atvaizdams parsisiųsti bei katalogui užpildyti. Atidarius repozitorijos aplanką, „PowerShell“ vykdoma:

```powershell
cd Database
Copy-Item .env.example .env
docker compose config --quiet
docker compose up -d --build
docker compose ps -a
docker compose logs -f scraper
```

„Linux“ ar „macOS“ aplinkoje vietoj `Copy-Item` naudoti `cp`.

Naršyklėje atidaryti [http://127.0.0.1:8080](http://127.0.0.1:8080). Atsilaisvinus terminalui po `Ctrl+C`, servisai lieka paleisti. `scraper` baigęs darbą turi rodyti `Exited (0)`. Pakartotinai jį paleidžia `docker compose run --rm scraper`. Jei prievadas užimtas, `.env` pakeisti `HTTP_PORT` ir naršyklėje naudoti tą prievadą. Pakeitus DB slaptažodį, tą patį pakeitimą reikia įrašyti į `DATABASE_URL`. Naudojant ankstesnį `postgres-cred.env`, jį galima perduoti su `docker compose --env-file postgres-cred.env ...`.

`docker compose down` sustabdo projektą ir išsaugo duomenis tomuose. [Gynimo komandos](Database/infrastructure/DEMO.md) ir [skaidrės](Database/infrastructure/Infrastruktura.pptx) apima tinklų izoliaciją, duomenų išlikimą ir paleidimą nuo nulio.

## Frontend prijungimas

`docker-compose.yml` faile pakeisti bandomojo `app` atvaizdą ir paleidimo komandą grupės aplikacija. Aplikacija turi klausytis `0.0.0.0:8080`, kad ją pasiektų Caddy. Palikti `frontend` bei `backend` tinklus ir tomą `mangadata:/data:ro`. Pašalinti bandomojo puslapio prijungimą prie `/www`. Perduoti `DATABASE_URL` iš `.env`, jei aplikacija jį naudoja, ir pakeisti `healthcheck` pagal aplikacijoje veikiantį adresą bei įrankį.

Duomenų bazėje keliai iki atsisiųstų failų įrašyti santykinai `/data` atžvilgiu. Viršeliai laikomi `/data/covers`, skyrių puslapiai – `/data/chapters`.

## Darbų pasidalijimas

- Marius – duomenų bazė, katalogo importas ir skyrių siuntimas.
- Paulius – mangų katalogo ir skaityklės sąsaja.
- Gedvinas – konteinerių tinklai, saugyklos, paleidimo instrukcija ir infrastruktūros demonstracija.
