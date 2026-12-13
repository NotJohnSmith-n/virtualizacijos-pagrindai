# Infrastruktūros demonstracija

Komandos skirtos „PowerShell“. Jas vykdyti iš `Database` aplanko, kuriame jau yra `.env`. Šiame pavyzdyje naudojamas atskiras Compose projekto vardas `manga-gynimas`. Jei tame pačiame kompiuteryje jau veikia kitas projektas, skelbiantis 8080 prievadą, prieš demonstraciją nustatyti laisvą `HTTP_PORT` faile `.env`.

## Paleidimas ir tinklai

```powershell
docker compose -p manga-gynimas up -d --wait db app proxy
docker compose -p manga-gynimas ps
curl.exe --fail http://127.0.0.1:8080/
docker compose -p manga-gynimas exec app nc -z -v -w 3 db 5432
docker compose -p manga-gynimas exec proxy nc -z -v -w 3 db 5432
$LASTEXITCODE
```

Naršyklėje atsidaro bandomasis puslapis. Ryšys iš `app` į `db` pavyksta. Iš `proxy` DB nepasiekiama, todėl paskutinės komandos išėjimo kodas skiriasi nuo `0`.

## Duomenų importas

```powershell
docker compose -p manga-gynimas run --rm --build scraper
```

`scraper` atsisiunčia duomenis iš išorinių API ir baigia darbą. Kad per gynimą nereikėtų laukti atsisiuntimo, importą galima paleisti prieš pristatymą. Tinklų ir tomų demonstracijai žemiau naudojami vietiniai bandomieji duomenys.

## Duomenų išlikimas

Įrašomas DB įrašas ir failas. Komanda su `scraper` čia paleidžia tik apvalkalą, kuris įrašo bandomąjį failą.

```powershell
docker compose -p manga-gynimas exec db sh -c 'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "CREATE TABLE IF NOT EXISTS infra_demo (id integer PRIMARY KEY); INSERT INTO infra_demo VALUES (42) ON CONFLICT DO NOTHING;"'
docker compose -p manga-gynimas run --rm --no-deps scraper sh -c 'echo 42 > /data/infrastructure-demo.txt'
docker compose -p manga-gynimas down
docker compose -p manga-gynimas up -d --wait db app proxy
docker compose -p manga-gynimas exec db sh -c 'psql -At -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT id FROM infra_demo;"'
docker compose -p manga-gynimas exec app cat /data/infrastructure-demo.txt
```

Abi skaitymo komandos išveda `42`. Taip pat galima patikrinti, kad `app` neturi rašymo teisės į šį tomą. Komanda grąžina klaidą `Read-only file system`.

```powershell
docker compose -p manga-gynimas exec app touch /data/rasymo-testas
```

## Paleidimas su tuščiais tomais

Kitam Compose projektui parinkus naują vardą sukuriami atskiri tomai. Pirma komanda sustabdo ankstesnį projektą, kad atlaisvintų HTTP prievadą.

```powershell
docker compose -p manga-gynimas down
docker compose -p manga-naujas up -d --build
docker compose -p manga-naujas ps -a
docker compose -p manga-naujas logs -f scraper
```

Kai `scraper` baigia darbą, `ps -a` rodo `Exited (0)`. Patikrinti, ar naršyklėje vėl atsidaro tas pats puslapis. Jei reikia kartoti šią demonstraciją su tuščiais tomais tuo pačiu vardu, `docker compose -p manga-naujas down -v` ištrina būtent `manga-naujas` projekto duomenis.
