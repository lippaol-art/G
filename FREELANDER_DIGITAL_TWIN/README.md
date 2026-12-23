# FREELANDER DIGITAL TWIN – Land Rover Freelander I (MY1999), 2.0 L-Series diesel

Techniczna rekonstrukcja konkretnego egzemplarza: Freelander I, rok modelowy 1999, 5 drzwi, rynek europejski,
kierownica po lewej stronie (LHD), silnik 2.0 L-Series (20T2N), skrzynia manualna PG1, fabryczna klimatyzacja,
ABS i szyberdach (uszkodzony), oryginalne felgi, nadwozie szare, tapicerka materiałowa szara.

> **Stan uczciwie:** gotowy jest model parametryczny **silnika L-Series** (226 typów części, 552 instancji – w tym
> 176 złączy z gwintem, 134 zespoły demontażowe, kinematyka, kontrola kolizji dwiema metodami: 0 kolizji w 60 położeniach wału),
> lista części całego pojazdu z katalogu (2 770 pozycji w 28 systemach – lokalnie)
> oraz przeglądarka 3D z demontażem. **Wszystkie bryły mają status D** (wymiary w większości założone), bo nie ma
> legalnie dostępnej dokumentacji fabrycznej z wymiarami. Nadwozie, skrzynia, zawieszenie, hamulce, instalacja
> elektryczna i wnętrze **nie mają jeszcze geometrii** (status E). Szczegóły: [DOCUMENTATION/QA_STATUS.md](DOCUMENTATION/QA_STATUS.md).

![Silnik L-Series w przeglądarce (bez przezroczystości)](DOCUMENTATION/img/viewer_engine_solid.jpg)

![Góra silnika: osłona „DIRECT INJECTION”, przewód dolotowy, bagnet i odpowietrzenie – układ według zdjęcia komory silnika właściciela](DOCUMENTATION/img/viewer_engine_top.jpg)

![Głowica po zdjęciu osłony i pokrywy wałka: wałek z krzywkami, nośnik, wtryskiwacze z przewodami, kolektor dolotowy](DOCUMENTATION/img/viewer_head_detail.jpg)

![Przeglądarka – widok rozstrzelony, kolory statusu QA](DOCUMENTATION/img/viewer_exploded_status.png)

Osprzęt silnika jeszcze bez geometrii (świadomie, zamiast brył-zastępników): kolektor wydechowy, EGR, turbosprężarka,
płaszcz wodny głowicy i węże chłodzenia, szyna paliwowa, alternator, rozrusznik, napęd osprzętu – lista w [ENGINE/README.md](ENGINE/README.md).

## Uruchomienie na Windows (bez instalacji)

1. Pobierz repozytorium (ZIP z GitHub lub `git clone`) i rozpakuj.
2. Kliknij dwukrotnie **`START_WINDOWS.bat`** w folderze `FREELANDER_DIGITAL_TWIN`.
   Uruchomi się lokalny serwer (PowerShell, tylko `localhost`) i domyślna przeglądarka z adresem
   `http://localhost:8314/GAME/index.html`. Zamknięcie czarnego okna zatrzymuje serwer.
3. Wymagana przeglądarka z WebGL 2 (aktualny Edge, Chrome lub Firefox).

Alternatywa (Windows/Linux/macOS z Pythonem 3): `python serve.py`.
Otwarcie `index.html` bezpośrednio z dysku nie zadziała – przeglądarki blokują wczytywanie modułów i modelu z `file://`.

## Co można zrobić w przeglądarce

* kliknąć dowolną część (lub wybrać ją z listy) → nazwa PL/EN, **funkcja**, numer części, pozycja BOM (strona
  katalogu, ilość, dopasowanie do egzemplarza), system, materiał (klasa i status), gabaryt, objętość, parametry
  wymiarowe z ich statusem i źródłem, status QA z uzasadnieniem, zależności montażowe;
* obracać/przybliżać widok, przekroje w osi X i Y, półprzezroczysty blok i głowica, widok rozstrzelony;
* **demontaż i montaż** zespołów z blokadami zgodnymi z kolejnością (np. głowica dopiero po wykręceniu 10 śrub,
  zdjęciu pasków rozrządu, kolektorów i wtryskiwaczy), demontaż/montaż całkowity, izolacja zespołu;
* animacja mechanizmu korbowo-tłokowego i rozrządu (wznios zaworów liczony z geometrii krzywek), wskaźnik suwów;
* filtr 28 systemów, kolorowanie wg materiału / statusu QA / systemu, pomiar odległości, obrys pojazdu;
* zakładki: lista części (BOM) z filtrami, dane techniczne ze statusami, źródła z licencjami.

## Struktura

| Folder | Zawartość |
|---|---|
| `DATABASE/` | dane źródłowe (JSON) i narzędzia: systemy, specyfikacja, materiały, ekstrakcja katalogu, baza SQLite |
| `ENGINE/` | podprojekt silnika L-Series: parametry CAD, generator modelu, lista części silnika, symulacja kinematyki |
| `MODELS_3D/engine_l_series/` | wynik: `engine_l_series.glb` (9,8 MB, kompresja meshopt), `manifest.json`, `interference_report.json`; `step/` (226 brył STEP) generowany lokalnie |
| `GAME/` | przeglądarka/symulator (HTML + JavaScript, three.js w `vendor/`), serwer PowerShell |
| `SOURCES/` | katalog źródeł (`sources_catalog.json`, 57 pozycji), skrypt pobierania, pliki z licencją pozwalającą na redystrybucję |
| `REFERENCE_PHOTOS/` | zdjęcia referencyjne z Wikimedia Commons (wolne licencje, z atrybucją) |
| `DOCUMENTATION/` | raport z badań, specyfikacja, status QA, architektura, plan, pytania do właściciela |
| `TESTS/` | testy automatyczne (pytest + test przeglądarki Playwright) |
| `BODY/`, `CHASSIS/`, `TRANSMISSION/`, `SUSPENSION/`, `BRAKES/`, `ELECTRICAL/`, `INTERIOR/`, `FASTENERS/`, `CAD/` | systemy bez geometrii – README opisuje stan danych i plan |

## Przebudowa i testy (opcjonalnie, wymaga Pythona 3.11+)

```
pip install cadquery trimesh numpy scipy manifold3d pdfplumber pytest
python SOURCES/fetch_sources.py --only rimmer_catalog   # katalog części (lokalnie, nie jest publikowany)
python DATABASE/tools/build_all.py                       # katalog → BOM → CAD → baza → dokumentacja
python -m pytest TESTS                                   # 44 testy (przeglądarka wymaga Node.js + playwright, test STEP – plików z opcji --step; bez nich te testy są pomijane)
```

## Zasady

* Status A–E przy każdej części i każdym wymiarze; **A tylko z dokumentacją producenta** – obecnie brak.
* Nie wymyślamy wymiarów: założenia są jawnie oznaczone jako D wraz z uzasadnieniem.
* Materiały: klasa tylko ze źródłem; właściwości fizyczne wyłącznie dla potwierdzonego gatunku (obecnie brak → E).
* Prawa autorskie: w repozytorium są tylko pliki z licencją pozwalającą na redystrybucję. Katalog Rimmer Bros
  i raport NHTSA są pobierane lokalnie skryptem; pełna lista części pojazdu powstaje lokalnie. Nie korzystamy
  z nieautoryzowanych kopii instrukcji ani nie obchodzimy zabezpieczeń serwisów.

Dokumenty: [Raport z badań](DOCUMENTATION/RESEARCH_REPORT.md) · [Specyfikacja](DOCUMENTATION/SPECIFICATIONS.md) ·
[Status QA](DOCUMENTATION/QA_STATUS.md) · [Architektura](DOCUMENTATION/ARCHITECTURE.md) ·
[Plan](DOCUMENTATION/ROADMAP.md) · [Pytania do właściciela](DOCUMENTATION/QUESTIONS_FOR_OWNER.md) ·
[Silnik](ENGINE/README.md)
