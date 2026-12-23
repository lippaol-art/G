# Raport z badań i stan rekonstrukcji (etap 1)

Egzemplarz: Land Rover Freelander I, MY1999, 5 drzwi, Europa, LHD, 2.0 L-Series diesel (20T2N), manual PG1,
A/C, ABS, szyberdach (uszkodzony), oryginalne felgi, szare nadwozie, szara tapicerka materiałowa.
Pełna lista źródeł z 10 wymaganymi atrybutami: [`SOURCES/sources_catalog.json`](../SOURCES/sources_catalog.json).

## 1. Zakres wyszukiwania

Przeszukano (wyszukiwarka internetowa, API i strony publiczne): Sketchfab (API wyszukiwania), Thingiverse (przez
kopie w Internet Archive), Printables, Cults3D, MakerWorld, GrabCAD, CGTrader, Free3D, 3DCADBrowser,
the-blueprints.com, Internet Archive, Scribd, Wikimedia Commons, Wikipedia, serwisy specyfikacji (carsales,
ultimatespecs, auto-data, tirewheelguide, mymotorlist, motorcarhistory), lrman.ru, fora (LandyZone,
landroverforums.com, AULRO), NHTSA, publiczny katalog części Rimmer Bros oraz publiczny katalog części producenta
JLR Classic (rysunki rozstrzelone silnika 2.0 L-Series – oglądane, nie zapisane).

Zasady: pobierane są wyłącznie pliki udostępnione publicznie przez ich właścicieli lub na wolnych licencjach. Nie
korzystano z nieautoryzowanych kopii (w wynikach wyszukiwania pojawiła się nieautoryzowana kopia instrukcji
remontu silnika LRL0157ENG – nie pobrano jej i nie podajemy adresu), nie obchodzono logowania, płatności ani
zabezpieczeń. Bezpośrednie zapytania do API GrabCAD/Thangs/Printables/Thingiverse/Cults3D/MakerWorld z nagłówkiem
imitującym przeglądarkę zostały zablokowane przez zasady tej sesji i nie były ponawiane innymi sposobami.

## 2. Liczby

| Pozycja | Liczba |
|---|---|
| Zidentyfikowane zasoby (wpisy w katalogu źródeł) | **51** – 16 modeli 3D, 12 dokumentów, 12 stron ze specyfikacjami i danymi, 6 sklepów z częściami (tytuły stron lub podsumowania wyszukiwarki), 1 katalog części producenta (JLR Classic), 1 kolekcja zdjęć, 1 rysunek, 1 artykuł, 1 wyszukiwanie bez wyników |
| Pobrane pliki źródłowe | **5** – katalog części Rimmer Bros (PDF, 27 998 132 B), raport NHTSA 4617 (PDF, 13 744 396 B), 3 archiwa Thingiverse (kopie z Internet Archive) – sumy kontrolne zgodne |
| Pobrane zdjęcia referencyjne | **7** z 103 w kategorii Commons „Land Rover Freelander (1st generation)” (wybór: wersja przedliftowa 1997–2000); ósme wybrane – HTTP 429 |
| W repozytorium | 3 archiwa Thingiverse + 7 zdjęć (licencje GPL-2.0 / CC BY-SA 3.0 / CC BY / CC BY-SA 4.0 / CC0 / PD – atrybucja w `SOURCES/downloads/ATTRIBUTION.md` i `REFERENCE_PHOTOS/commons/ATTRIBUTION.md`) |
| Tylko lokalnie (prawa autorskie) | katalog Rimmer, raport NHTSA (pobiera `SOURCES/fetch_sources.py`) |
| Pliki CAD (STEP/IGES) Freelandera I lub silnika L-Series znalezione w legalnych, darmowych źródłach | **0** |

## 3. Modele 3D – ocena przydatności

| Źródło | Co to jest | Licencja | Status | Ocena |
|---|---|---|---|---|
| Sketchfab 5b905383… „Freelander MK1 (L314) 1997–2006” | siatka nadwozia, 455 639 ścian | CC BY 4.0 (potwierdzona w API) | pobrano lokalnie 2026-12-22 (38,3 MB, poza repozytorium) | **odrzucony jako geometria**: przód jak po liftingu (porównanie ze zdjęciem z 1998 r., ocena wizualna), felgi aluminiowe zamiast stalowych; po skalowaniu do rozstawu osi 2555 mm rozstaw kół zgodny (1535/1559 vs 1534/1545 mm), ale długość +3,2% i szerokość +8,7% względem danych C |
| Sketchfab e2970fa6… „Freelander 2004” | siatka low-poly, 9 571 ścian | CC BY | nie pobrano (token) | wersja po liftingu – do MY1999 tylko orientacyjnie |
| Sketchfab e2a4803b…, 9cbda9e3…, 053e35b3… | inne siatki | różne | odrzucone | prawdopodobny reupload / niska wartość / zbyt uproszczony (586 ścian) |
| Thingiverse 5824591 – spinki wykładziny | 3× OBJ | GPL-2.0 | pobrano, w repo | **bez zmian** jako referencja akcesorium (zgodność z OEM niezweryfikowana, C) |
| Thingiverse 572862 – narzędzie LRT-60-010/1 (łożysko VCU) | STL | CC BY-SA 3.0 | pobrano, w repo | **bez zmian** jako narzędzie serwisowe (nie część pojazdu) |
| Thingiverse 2962961 – nakładki nakrętek kół | STL | CC BY-SA 3.0 | pobrano, w repo | **bez zmian** jako akcesorium (generacja niepodana) |
| Printables 1212402, 929556; Cults3D 1855056; MakerWorld 2252540 | drobne akcesoria | różne | strony niedostępne z tego środowiska | do pobrania ręcznie; małe znaczenie |
| CGTrader, 3DCADBrowser | modele nadwozia | płatne | nie pobrano | możliwy zakup; jakość nieznana |
| Free3D (LR2), the-blueprints (2015) | Freelander 2 | – | odrzucone | inna generacja |
| GrabCAD | – | – | brak wyników | – |

**Wniosek:** nie istnieje legalnie dostępny, darmowy model CAD silnika L-Series ani żadnego podzespołu
Freelandera I. Silnik został **odtworzony od zera** parametrycznie (status D), a pozostałe systemy wymagają
rekonstrukcji od zera po zdobyciu danych (pomiary, zdjęcia, dokumentacja).

## 4. Dokumentacja

| Dokument | Dostęp | Wykorzystanie |
|---|---|---|
| Katalog części Rimmer Bros 07/2017 (203 str.) | publiczny PDF, lokalnie | numery części LR, ilości, punkty zmian VIN/numeru silnika, struktura zespołów → lista części (status B dla tożsamości części) |
| Katalog części JLR Classic – silnik 2.0L I4 8v TCIE (28 sekcji z rysunkami rozstrzelonymi) | publiczne strony producenta; rysunki © JLR obejrzane, **nie zapisane w repozytorium** | nazwy i numery pozycji; układ części z rysunków (interpretacja – C): oba kolektory po stronie +Y ze wspólną uszczelką LKJ100790 (8 otworów S-L-L-S-S-L-L-S) → zawory W-D-D-W-W-D-D-W; tuleje LKS100150L pod nakrętkami szpilek kolektora wydechowego; wtryskiwacze, świece i wylot cieczy z przodu głowicy (LB0011); 5 pokryw łożysk głównych po 2 śruby (LB0104). Rysunki LB0041, LB0042 i LB0012A pokazują inny silnik (np. 4 wyloty kanałów; tłoki 16-zaworowe) – odrzucone jako dowód. Rysunki pokazują układ, nie wymiary |
| Raport NHTSA 4617 (FMVSS 201U, Freelander MY2004) | domena publiczna (USA), lokalnie | wnętrze/słupki – skan, **OCR jeszcze nie wykonany** |
| Wikipedia (L-series, Freelander), serwisy specyfikacji, lrman.ru | strony WWW | dane techniczne (status C; B gdy zgodne źródła lub obliczenie) |
| LRL0157ENG – instrukcja remontu silnika L-Series | © Land Rover, brak legalnej darmowej kopii | **kluczowa dla statusu A/B silnika** – zalecany legalny zakup/dostęp (TOPIx) |
| Instrukcja warsztatowa MY1998–2000 (reprint), Haynes 5571 | do kupienia/wypożyczenia | procedury, momenty, schematy |
| SAE 980175 „The New Rover L-Series Diesel Engine” | płatna publikacja | dane konstrukcyjne silnika |
| Scribd: „Freelander Workshop To2001”, „The PG1 Gearbox” | wgrane przez osoby trzecie | nie pobrano (prawa autorskie) |
| Schematy elektryczne MY1999 | brak legalnego źródła | instalacja elektryczna: status E |

## 5. Co zostało zbudowane

| Wynik | Stan |
|---|---|
| Lista części pojazdu z katalogu: 2 770 pozycji, 28 systemów, deterministyczne ID `FL-<SYSTEM>-<HEX>`, dopasowanie do egzemplarza z uzasadnieniem | lokalnie (`DATABASE/build/`), w repo narzędzia i liczby; dopasowanie: 2 548 pasuje, 192 opcja niepotwierdzona, 13 niejednoznaczne źródło, 9 wymaga numeru silnika, 8 wymaga VIN |
| Lista części silnika: 341 pozycji z numerami oryginalnymi i stronami katalogu | `ENGINE/data/engine_bom_l_series.json` |
| Specyfikacja ze statusami i źródłami | `DATABASE/data/specs.json` → [SPECIFICATIONS.md](SPECIFICATIONS.md) |
| Model parametryczny silnika: 226 typów części (bryły STEP generowane lokalnie), 552 instancji (176 złączy z gwintem helikalnym), 134 zespoły demontażowe z zależnościami, kinematyka, kontrola kolizji statycznych/ruchomych (dwie metody, także pary złączone) i grubości ścianek głowicy oraz bloku (płaszcz wodny) | `MODELS_3D/engine_l_series/` – **224 typy status D, 2 status C** |
| Baza SQLite (systemy, źródła, specyfikacja, BOM, numery, części CAD, zespoły, zależności, instancje, parametry) | `DATABASE/build/freelander.sqlite` (generowana) |
| Przeglądarka/symulator 3D dla Windows | `START_WINDOWS.bat` → `GAME/` |
| Symulacja kinematyki 720° (tłoki, prędkości, wznios zaworów) | `ENGINE/sim/` – status D (długość korbowodu i krzywki założone) |
| Testy: 44 (dane, CAD, powiązania BOM ↔ 3D i ilości złączy względem katalogu, ponowny import STEP, raport kolizji aktualny i czysty, kodowanie GLB, zgodność krzywek z animacją, filtr katalogu, parser, schemat instalacji elektrycznej, przeglądarka – 14 sprawdzeń) | `TESTS/` – 44 przechodzą (23.12.2026, z plikami STEP z `build_engine.py --step`); bez tych plików ponowny import STEP jest pomijany |

## 6. Czego brakuje (brak geometrii – status E)

Nadwozie i jego elementy, wnętrze, drzwi, szyby, szyberdach, oświetlenie, skrzynia PG1, IRD, wał napędowy z VCU,
tylny most, półosie, zawieszenie przednie i tylne, układ kierowniczy, hamulce, ABS, klimatyzacja, ogrzewanie,
koła, instalacja elektryczna (przewody), a w silniku: wnętrze pompy wtryskowej, kolektor wydechowy, EGR, turbosprężarka,
alternator, rozrusznik, pompa wspomagania i sprężarka klimatyzacji z napędem, czujniki, wiązki, szyna paliwowa,
przewody chłodzące, chłodnica powietrza.
Liczby pozycji katalogowych na system: [QA_STATUS.md](QA_STATUS.md).

## 7. Ograniczenia

* Brak dokumentacji fabrycznej z wymiarami → żaden element nie ma statusu A; geometria silnika poza średnicą
  cylindra i skokiem (B) to założenia (D). Liczba łożysk głównych: 5 (C – rysunek JLR LB0104, 5 pokryw po
  2 śruby); katalog Rimmer podaje 8 śrub pokryw i 8 kołków ustalających – różnica niewyjaśniona.
* Katalog Rimmer obejmuje części dostępne w sprzedaży w 2017 r. – nie jest pełnym katalogiem fabrycznym.
* Dopasowanie pozycji do egzemplarza jest automatyczne (reguły tekstowe) – wymaga przeglądu; 8 pozycji wymaga VIN,
  9 numeru silnika (zmiana przy 17N000186/187: pasek 114/112 zębów, śruba napinacza M8/M10, 3 lub 4 świece).
  Model 3D pokazuje wariant od 17N000187 (4 świece, pasek LHN100760) – założenie (D), żeby nie łączyć części
  z dwóch wariantów; numer silnika właściciela rozstrzygnie wybór.
* Przednie półosie: w katalogu (str. 60) obie kolumny opisane jako „2.0 TD4 / 2.5 KV6”, a jedna zawiera tłumik
  „do VIN YA999999” – właściwe pozycje dla L-Series nieustalone (13 pozycji „niejednoznaczne źródło”).
* Przeglądarka przetestowana w Chromium (Linux, bez okna) przez serwer Python i serwer PowerShell 7.4.6; **na
  Windows nie testowano** (brak maszyny Windows w tym środowisku).

## 8. Plan

Szczegóły i priorytety: [ROADMAP.md](ROADMAP.md). Najważniejsze: odpowiedzi właściciela
([QUESTIONS_FOR_OWNER.md](QUESTIONS_FOR_OWNER.md)) – VIN, numer silnika, zdjęcia i kilka pomiarów; legalna
instrukcja LRL0157ENG (podniesie silnik do statusu A/B); następnie skrzynia PG1/IRD i zawieszenie.
