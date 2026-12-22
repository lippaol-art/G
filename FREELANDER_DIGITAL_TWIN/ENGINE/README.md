# ENGINE – silnik Rover L-Series 2.0 TCIE (20T2N)

Osobny podprojekt silnika. Systemy: 2 `ENG`, 3 `FUEL`, 4 `LUB`, 5 `COOL`, 6 `AIRX` (pliki tych systemów są tutaj).

## Pliki

| Plik | Zawartość |
|---|---|
| `cad/params_l_series.json` | 89 parametrów wymiarowych: 10 B, 18 C, 61 D – każdy z polem `status` i `source` |
| `cad/engine_layout.py` | układ współrzędnych silnika i wymiary pochodne wspólne dla części (osie, płaszczyzny, rozstawy) |
| `cad/cadlib.py`, `cad/fasteners.py` | biblioteka brył: gwinty helikalne, sprężyny, otwory gwintowane, śruby/nakrętki/kołki |
| `cad/parts_core.py`, `parts_recip.py`, `parts_head.py`, `parts_timing.py`, `parts_aux.py`, `parts_lube.py` | bryły części (blok i wał, tłoki i korbowody, głowica i rozrząd zaworowy, rozrząd paskowy, układ wtryskowy, smarowanie) |
| `cad/assembly.py` | **jedno źródło** złożenia: typy części (numer, materiał, status QA, uzasadnienie, funkcja), instancje z położeniem, zespoły demontażu z zależnościami, rola w ruchu |
| `cad/check_interference.py` | kontrola złożenia → `MODELS_3D/engine_l_series/interference_report.json` |
| `cad/build_engine.py` | GLB z hierarchią węzłów + manifest; z `--step` także lokalne pliki STEP (poza repozytorium); objętości z całkowania o dokładności 10⁻⁶ (domyślne `Volume()` myliło się do 10⁻³ przy powierzchniach B-spline) |
| `cad/glb_meshopt.mjs` | kompresja GLB (EXT_meshopt_compression + KHR_mesh_quantization, Node.js): 39,4 → 7,6 MB; pozycje float32, zmierzony błąd ≤ 0,00195 mm, normalne ≤ 1,2°; wynik dekodowany i sprawdzany dekoderem przeglądarki; `--decode` daje zwykły GLB dla innych narzędzi |
| `cad/vendor/meshopt_encoder.mjs` | koder meshoptimizer 1.3.0 (MIT, licencja w `LICENSE_meshoptimizer.md`) |
| `data/engine_bom_l_series.json` | 341 pozycji listy części silnika z katalogu Rimmer (numery LR, ilości, strona, dopasowanie do MY1999) |
| `sim/kinematics.py` | kinematyka tłok–korbowód–wał i wzniosy zaworów (te same wzory co animacja w przeglądarce) |
| `sim/out/kinematics_720.csv` | wynik: 1440 wierszy (krok 0,5° OWK), położenie i prędkość tłoków, wzniosy zaworów |

Wynik CAD: `MODELS_3D/engine_l_series/` (`engine_l_series.glb` – 200 siatek, 1,23 mln trójkątów w typach części,
3,11 mln w scenie, GLB 7,6 MB; `manifest.json`, `interference_report.json`; `step/*.step` tylko lokalnie). Siatki
z tolerancją 0,0012 × przekątna części, w granicach 0,02–0,08 mm, kąt 0,25 rad; bryły dokładne są w plikach STEP. Tabela parametrów i statusy części: `DOCUMENTATION/SPECIFICATIONS.md`,
`DOCUMENTATION/QA_STATUS.md` (generowane).

## Co jest zamodelowane (200 typów części, 513 instancji, 121 zespołów demontażu)

* **Blok i dół silnika:** blok z kanałami olejowymi, zaślepkami i kołkami, 5 pokryw łożysk głównych (wycięcia pod
  noski panewek, gniazda języczków półpierścieni), 10 panewek głównych, 2 półpierścienie oporowe, wał korbowy
  (promienie przejścia czopów, przeciwciężary, wiercenia), koło zamachowe z wieńcem, płyta tylna, obudowa
  tylnego uszczelniacza.
* **Tłoki i korbowody (×4):** tłok z komorą spalania, wybraniami zaworów i świecy, rowkami pierścieni i otworami
  spływu oleju, 3 pierścienie, sworzeń, 2 pierścienie osadcze, korbowód i pokrywa (wycięcia pod noski panewek),
  tulejka główki, 2 panewki, 2 śruby, 2 nakrętki; dysze chłodzenia tłoków ze śrubami drążonymi.
* **Głowica i rozrząd zaworowy:** głowica (kanały z gardzielami, gniazda popychaczy, prowadnice, gniazda
  wstawiane, otwory wtryskiwaczy i świec), uszczelka 1,20 mm, 10 śrub, nośnik wałka, wałek z krzywkami
  i uszczelniaczami, 8 popychaczy, 8 zaworów, 8 sprężyn, talerzyki, 16 klinów, uszczelniacze trzonków, pokrywa
  wałka z uszczelką (pętle wokół śrub), korek wlewu, osłona silnika.
* **Rozrząd paskowy:** przód – koło wału z wpustem, koło wałka z tłumikiem, napinacz ze sprężyną skrętną, rolka
  prowadząca, pasek, koło pasowe z tłumikiem, osłony; tył (napęd pompy) – piasta i koło wałka, koło pompy,
  napinacz, pasek, osłony.
* **Układ wtryskowy:** pompa rozdzielaczowa z elektrozaworem i **osobnym, obracającym się wałkiem napędowym**,
  4 wtryskiwacze z dociskami i podkładkami, przewody wtryskowe z nakrętkami i obejmami, przewody przelewowe,
  4 świece żarowe z wiązką.
* **Smarowanie:** pompa oleju (obudowa, wirniki), miska, smok, bagnet z rurką, filtr i króciec, zawór redukcyjny,
  termostat oleju, włącznik ciśnienia, chłodnica oleju z rurami (pokrywy na 6 śrubach 4378449 = M6×25 wg
  sprzedawcy – C), czujnik temperatury, dławik zasilania głowicy.
* **Chłodzenie (część silnikowa):** płaszcz wodny bloku (cylindry syjamskie, kolumny śrub głowicy, nadlew gniazda
  czujnika położenia wału, przeloty do 6 zaślepek bocznych i zaślepki tylnej), króciec wylotu cieczy PEQ100710L
  z uszczelką profilową PES100130L i 4 śrubami FS108207L (M8×20), termostat cieczy w pokrywie chłodnicy oleju.
  Kształt króćca wg zdjęcia sprzedawcy części, wymiary D.
* **Złącza:** 152 instancje śrub, wkrętów, szpilek i korków z gwintem helikalnym; rdzeń każdego złącza jest
  sprawdzany względem otworów (etap `probe`).

**Celowo nie zamodelowane (zapisane w manifeście jako `pending_systems`):** pompa cieczy z obudową i pokrywą,
płaszcz wodny głowicy, przewody i węże (COOL); kolektory, turbosprężarka (AIRX); alternator z pompą podciśnienia, rozrusznik,
czujniki (ELEC); napęd osprzętu, pompa wspomagania, sprężarka klimatyzacji, łapy silnika. Wcześniejsze obwiednie
tych zespołów usunięto, bo nie odpowiadały budowie części.

**Statusy QA typów części: 198 D, 2 C, brak A i B.** Średnica cylindra i skok są potwierdzone (B), ale kształty
i większość wymiarów części to założenia rekonstrukcyjne – nie ma legalnie dostępnych rysunków producenta.

## Kontrola złożenia (`check_interference.py`, ok. 10 min na 4 rdzeniach)

| Etap | Co sprawdza | Ostatni wynik |
|---|---|---|
| `static` | wszystkie pary instancji (z wstępnym odrzuceniem po gabarytach) w położeniu θ = 0; część wspólna > 0,5 mm³ = kolizja | 0 kolizji |
| `probe` | rdzeń trzpienia każdej śruby/szpilki/korka (walec 0,8·d) musi leżeć w otworach – wykrywa za długie śruby i przesunięte otwory | 0 niezgodności (152 złącza) |
| `moving` | wał, tłoki, korbowody, rolki 0…330°, zawory i popychacze 0…690° co 30° oraz GMP przepłukania −15…+15° | 0 kolizji |
| `walls` | minimalne ścianki w głowicy między wnękami (kanały, gniazda zaworów i popychaczy, prowadnice, otwory wtryskiwaczy, świec, śrub) oraz w bloku między płaszczem wodnym a cylindrami, gwintami, kanałami oleju, gniazdami i obrysem zewnętrznym; błąd < 1,5 mm, uwaga < 2,5 mm | 207 par, 0 błędów; głowica: najcieńsza 1,88 mm (wtryskiwacz – gniazdo wydechowe), 16 uwag; blok: najcieńsza 3,95 mm (płaszcz – gniazdo tulei ustalającej głowicy) |

Sprężyna zaworu: najmniejsza długość pracy 29,0 mm, długość zblokowana 27,0 mm – zapas 2,0 mm.
Raport ma skrót źródeł (`source_sha256`); test projektu odrzuca raport niezgodny z bieżącymi plikami.
Brak kolizji oznacza spójność modelu rekonstrukcyjnego, **nie** zgodność z rysunkami producenta.

Błędy konstrukcyjne znalezione tą kontrolą i poprawione w modelu (wszystkie wartości nadal D):
przeciwciężary wału uderzały w płaszcz tłoka w DMP (promień 80 → 72 mm), gniazda zaworów nachodziły na siebie
i na otwór wtryskiwacza (ścianka gniazda 3,5 → 2,0 mm, końcówka wtryskiwacza przesunięta), kanały przebijały
gniazda sprężyn zaworów (nowy przebieg kanału z gardzielą), śruby koła zamachowego wychodziły w bieżnię
uszczelniacza (średnica podziałowa 75 → 66 mm), kołek koła zamachowego trafiał w otwór śruby, noski panewek nie
miały wycięć, uszczelka pokrywy wałka była przebita śrubami, półpierścienie oporowe dawały luz osiowy 2,6 mm
(teraz 0,2 mm), wpust pompy był na nieruchomym korpusie, sprężyna napinacza wystawała pod łeb śruby, dno
pogłębienia pod kulkę zaślepiającą było styczne do kanału olejowego, otwór powrotu oleju z turbosprężarki był
ślepy (kończył się w litym materiale nad skrzynią korbową, a gwinty M6 kołnierza wypadały poza ścianę – teraz
prowadzi do wnęki między ścianami łożysk 4–5, na płaskim nadlewie), śruby pokryw chłodnicy oleju były za krótkie
względem numeru (M6×16 założone → M6×25 wg sprzedawcy, nadlewy gwintowane wydłużone do 18 mm).

## Kinematyka (sprawdzona testami)

* skok 88,9 mm (B): GMP z = 189,45 mm, DMP z = 100,55 mm (przy założonym L = 145 mm, D);
* pojemność: 4 × π/4 × 84,5² × 88,9 = 1 994 183 mm³ = 1994,2 cm³ (katalogowo 1994 cm³, B);
* kolejność zapłonu 1-3-4-2 (C), czopy [0, 180, 180, 0]°;
* wzniosy zaworów wynikają z geometrii krzywki (popychacz płaski); test sprawdza na siatce GLB, że nosek krzywki
  naciska zawór zgodnie z animacją. Czas otwarcia z geometrii: 4·acos(8,5/17,5) = 243,76° OWK (D);
* przeglądarka obraca też koła i rolki rozrządu, wałek pompy wtryskowej (½ prędkości wału) i ściska sprężyny
  zaworów zgodnie ze wzniosem;
* średnia prędkość tłoka przy 4000 obr/min: 2 × 0,0889 m × 4000/60 s⁻¹ = 11,85 m/s.

## Znane niepewności

* liczba łożysk głównych (założono 5) wobec 8 śrub pokryw w katalogu (BDU1934L) – układ niepotwierdzony;
* rozbieżności i niejasności w katalogu Rimmer 2017 (pozycje oznaczone filtrem jako pasujące):
  * LFH100160L występuje dwa razy (str. 21 „bolt, crankshaft pulley”, str. 22 „bolt, crankshaft gear”) – model
    przyjmuje jedną śrubę mocującą koło pasowe i koło zębate;
  * LQX100120L (korek termostatu oleju) i LRH100000L (podkładka) występują na str. 22 i 34 – model ma po 1 szt.;
  * PEP103060 („fuel rail ass’y, feed and return”, str. 44; także str. 33) oraz MSP101070/MSP101080 („pipe
    assembly, fuel rail feed to RH/LH injectors”, str. 44) opisują listwę paliwową, a pompa rozdzielaczowa VP37
    zasila każdy wtryskiwacz osobnym przewodem. Interpretacja (niepotwierdzona): pozycje mogą dotyczyć innego
    silnika; model ma 4 przewody wysokiego ciśnienia bez numeru katalogowego;
  * LPY100100 („adaptor, oil drain”, str. 22) – funkcja i miejsce montażu nieustalone, część nie jest zamodelowana;
* pompa cieczy – napęd i położenie na bloku niepotwierdzone. Katalog (B): pompa PEB102420L z pierścieniami
  PFQ10001L i ERR6711 („'O' ring, water pump nose”), pokrywa tylna PEN100440L na 5 śrubach 4378449, obudowa
  ze wspornikiem ERR6249 (z klimatyzacją; bez – ERR6641L) z 2 kołkami ustalającymi pompę wspomagania ERR3286.
  Sprzedawcy opisują ERR6711 jako pierścień pompy wody silnika 2.0 L-Series i zespołów pompa wspomagania/pompa wody
  Td5 ([LR Direct](https://www.lrdirect.com/err6711-ring-sealmng)) – C. Interpretacja (niepotwierdzona): pompa
  wspomagania osadzona na wspólnej obudowie z pompą cieczy i ją napędza. Brak zdjęcia lub rysunku z położeniem;
* części zależne od numeru silnika (punkt zmiany 17N000186/17N000187): pasek 114 zębów (LHN100610) lub 112 zębów
  (LHN100760), 3 lub 4 świece żarowe, śruba napinacza M8 lub M10. Model pokazuje wariant od 17N000187 (4 świece,
  pasek LHN100760) – to założenie (D);
* położenie końcówki wtryskiwacza i świecy, ścianka gniazd zaworów, przebieg kanałów, średnica podziałowa śrub
  koła zamachowego, promień przeciwciężarów i luz osiowy wału zostały dobrane tak, by złożenie było spójne
  (kontrola powyżej) – to założenia D, nie wymiary fabryczne;
* momenty dokręcania, luzy, masy części: E.

## Przebudowa

```
python ENGINE/cad/check_interference.py      # kontrola złożenia → raport (ok. 10 min, 4 procesy)
python ENGINE/cad/build_engine.py            # GLB + manifest (bryły z pamięci podręcznej BREP)
python ENGINE/cad/build_engine.py --step     # dodatkowo lokalne pliki STEP (MODELS_3D/engine_l_series/step/)
python ENGINE/sim/kinematics.py --rpm 4000 --plot
python DATABASE/tools/build_all.py           # cały łańcuch: katalog → BOM → kontrola → CAD → baza → dokumentacja
```
