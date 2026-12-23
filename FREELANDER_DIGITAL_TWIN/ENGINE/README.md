# ENGINE – silnik Rover L-Series 2.0 TCIE (20T2N)

Osobny podprojekt silnika. Systemy: 2 `ENG`, 3 `FUEL`, 4 `LUB`, 5 `COOL`, 6 `AIRX` (pliki tych systemów są tutaj).

## Pliki

| Plik | Zawartość |
|---|---|
| `cad/params_l_series.json` | 90 parametrów wymiarowych: 10 B, 21 C, 59 D – każdy z polem `status` i `source` |
| `cad/engine_layout.py` | układ współrzędnych silnika i wymiary pochodne wspólne dla części (osie, płaszczyzny, rozstawy) |
| `cad/cadlib.py`, `cad/fasteners.py` | biblioteka brył: gwinty helikalne, sprężyny, otwory gwintowane, śruby/nakrętki/kołki |
| `cad/parts_core.py`, `parts_recip.py`, `parts_head.py`, `parts_cover.py`, `parts_timing.py`, `parts_aux.py`, `parts_intake.py`, `parts_lube.py`, `parts_cool.py` | bryły części (blok i wał, tłoki i korbowody, głowica i rozrząd zaworowy, pokrywa wałka z korkiem wlewu i osłona silnika, rozrząd paskowy, układ wtryskowy, dolot i odpowietrzenie, smarowanie, chłodzenie) |
| `cad/assembly.py` | **jedno źródło** złożenia: typy części (numer, materiał, status QA, uzasadnienie, funkcja), instancje z położeniem, zespoły demontażu z zależnościami, rola w ruchu |
| `cad/check_interference.py` | kontrola złożenia → `MODELS_3D/engine_l_series/interference_report.json` |
| `cad/mesh_check.py` | druga, niezależna metoda kontroli części wspólnych: siatki i biblioteka [Manifold](https://github.com/elalish/manifold) (`manifold3d`, Apache-2.0) |
| `cad/build_engine.py` | GLB z hierarchią węzłów + manifest; z `--step` także lokalne pliki STEP (poza repozytorium); objętości z całkowania o dokładności 10⁻⁶ (domyślne `Volume()` myliło się do 10⁻³ przy powierzchniach B-spline) |
| `cad/glb_meshopt.mjs` | kompresja GLB (EXT_meshopt_compression + KHR_mesh_quantization, Node.js): 46,3 → 10,0 MB; pozycje float32, zmierzony błąd ≤ 0,00195 mm, normalne int16 ≤ 0,06°; wynik dekodowany i sprawdzany dekoderem przeglądarki; `--decode` daje zwykły GLB dla innych narzędzi |
| `cad/vendor/meshopt_encoder.mjs` | koder meshoptimizer 1.3.0 (MIT, licencja w `LICENSE_meshoptimizer.md`) |
| `data/engine_bom_l_series.json` | 341 pozycji listy części silnika z katalogu Rimmer (numery LR, ilości, strona, dopasowanie do MY1999) |
| `sim/kinematics.py` | kinematyka tłok–korbowód–wał i wzniosy zaworów (te same wzory co animacja w przeglądarce) |
| `sim/out/kinematics_720.csv` | wynik: 1440 wierszy (krok 0,5° OWK), położenie i prędkość tłoków, wzniosy zaworów |

Wynik CAD: `MODELS_3D/engine_l_series/` (`engine_l_series.glb` – 228 siatek w typach części, 3,60 mln trójkątów
w scenie, GLB 10,0 MB; `manifest.json`, `interference_report.json`; `step/*.step` tylko lokalnie). Siatki
z tolerancją 0,0012 × przekątna części, w granicach 0,02–0,08 mm, kąt 0,25 rad; normalne do cieniowania są liczone z powierzchni CAD, nie z trójkątów; bryły dokładne są w plikach STEP. Tabela parametrów i statusy części: `DOCUMENTATION/SPECIFICATIONS.md`,
`DOCUMENTATION/QA_STATUS.md` (generowane).

## Co jest zamodelowane (228 typów części, 567 instancji, 136 zespołów demontażu)

* **Blok i dół silnika:** blok z kanałami olejowymi, zaślepkami i kołkami, 5 pokryw łożysk głównych (wycięcia pod
  noski panewek, gniazda języczków półpierścieni), 10 panewek głównych, 2 półpierścienie oporowe, wał korbowy
  (promienie przejścia czopów, przeciwciężary, wiercenia), koło zamachowe z wieńcem, płyta tylna, obudowa
  tylnego uszczelniacza.
* **Tłoki i korbowody (×4):** tłok z komorą spalania, wybraniami zaworów i świecy, rowkami pierścieni i otworami
  spływu oleju, 3 pierścienie, sworzeń, 2 pierścienie osadcze, korbowód i pokrywa (wycięcia pod noski panewek),
  tulejka główki, 2 panewki, 2 śruby, 2 nakrętki; dysze chłodzenia tłoków ze śrubami drążonymi.
* **Głowica i rozrząd zaworowy:** głowica (kanały z gardzielami, gniazda popychaczy, prowadnice, gniazda
  wstawiane; ściana przednia z kolumnami śrub, skośnymi podstawami wtryskiwaczy, wnękami świec, przylgą wylotu
  cieczy i blokiem ucha do podnoszenia), zawory wzdłuż głowicy w kolejności W-D-D-W-W-D-D-W (cylindry 2 i 4
  w odbiciu lustrzanym), wszystkie 8 kanałów wychodzi na jedną ścianę (+Y) z przylgą kolektorów i 12 gwintami M8
  (4 szpilki kolektora wydechowego, 2 ucha wydechowe, 6 mocowań dolotu – układ wg zdjęcia uszczelki LKJ100790,
  D), uszczelka 1,20 mm, 10 śrub w płaszczyźnie podziału głowica/nośnik, nośnik wałka, wałek z krzywkami
  i uszczelniaczami, 8 popychaczy, 8 zaworów, 8 sprężyn, talerzyki, 16 klinów, uszczelniacze trzonków, pokrywa
  wałka z uszczelką (4 półokrągłe wycięcia nad wtryskiwaczami), żółty korek wlewu oleju, ucho do podnoszenia.
* **Osłona silnika ERR5558** (według zdjęcia komory silnika właściciela): środkowy garb z 7 rowkami, owalny znaczek,
  napis „DIRECT INJECTION”, trzy wkręty, wnęka z otworem na żółty uchwyt bagnetu, łuk na przewód dolotowy.
* **Dolot i odpowietrzenie:** uszczelka kolektorów LKJ100790, kolektor dolotowy LKB106700L z komorą nad kanałami,
  kanał LKB106420L nad pokrywą wałka z uszczelką WAL100120, przewód PNH101720 od chłodnicy powietrza (początek),
  przewód odpowietrzenia ERR6161 i zawór regulacji podciśnienia LLN100140L.
* **Kolektor wydechowy** ERR6154 (żeliwo): trzy kołnierze (1 / 2 / 1 okno), rura zbiorcza za głowicą, kołnierz
  turbosprężarki przy skrzyni biegów z przylgą do góry, króciec EGR w połowie długości, listwy i półki jak na rysunku;
  4 szpilki TE108101L z tulejkami LKS100150L i nakrętkami FN108046 oraz 2 śruby FT108301ML. Tulejka i nakrętka
  dociskają jednocześnie ucho kolektora dolotowego i kołnierz wydechowego. Najcieńsza ścianka 3,3 mm.
* **Rozrząd paskowy:** przód – koło wału z wpustem, koło wałka z tłumikiem, napinacz ze sprężyną skrętną, rolka
  prowadząca, pasek, koło pasowe z tłumikiem, osłony; tył (napęd pompy) – piasta i koło wałka, koło pompy,
  napinacz, pasek, osłony.
* **Układ wtryskowy:** pompa rozdzielaczowa z elektrozaworem i **osobnym, obracającym się wałkiem napędowym**,
  4 wtryskiwacze od przodu głowicy (−Y) z dociskami i podkładkami, 4 przewody wtryskowe równej długości (470,7 mm
  w modelu, D) z nakrętkami i obejmami, przewody przelewowe z końcówkami, 4 świece żarowe z wiązką.
* **Smarowanie:** pompa oleju (obudowa, wirniki), miska, smok, bagnet z żółtym uchwytem w rurce w kształcie S
  (przód silnika, wspornik na głowicy), filtr i króciec, zawór redukcyjny,
  termostat oleju, włącznik ciśnienia, chłodnica oleju z rurami (pokrywy na 6 śrubach 4378449 = M6×25 wg
  sprzedawcy – C), czujnik temperatury, dławik zasilania głowicy.
* **Chłodzenie (część silnikowa):** płaszcz wodny bloku (cylindry syjamskie, kolumny śrub głowicy, nadlew gniazda
  czujnika położenia wału, przeloty do 6 zaślepek bocznych i zaślepki tylnej), króciec wylotu cieczy PEQ100710L
  na przedniej ścianie głowicy przy rozrządzie z uszczelką profilową PES100130L i 4 śrubami FS108207L (M8×20), termostat cieczy w pokrywie chłodnicy oleju.
  Kształt króćca wg zdjęcia sprzedawcy części, wymiary D.
  **Zespół pompy cieczy** (skład i numery – katalog, B): obudowa ze wspornikiem ERR6249 (wersja z klimatyzacją)
  z 2 kołkami ERR3286 ustalającymi pompę wspomagania i 3 śrubami M8×20 do bloku (bez numeru w katalogu – D),
  wkład pompy PEB102420L (kołnierz z 5 uszami i 4 oknami przepływu, korpus łożyskowania z noskiem, wirnik ⌀66 mm
  z 7 łopatkami), pierścień O noska ERR6711, komplet pierścieni D PFQ10001L (obudowa–kołnierz, kołnierz–pokrywa,
  przelot obudowa–blok), pokrywa tylna PEN100440L z osiowym króćcem wlotu i 4 żebrami, 5 śrub 4378449 (M6×25 – C).
  W bloku: 3 nadlewy z gwintami M8 i nadlew przelotu ⌀12 do płaszcza wodnego. Kształty pompy i pokrywy wg zdjęć
  w katalogu (C), położenie i wymiary – D (szczegóły w „Znane niepewności”).
* **Złącza:** 182 instancje śrub, wkrętów, szpilek i korków z gwintem helikalnym; rdzeń każdego złącza jest
  sprawdzany względem otworów (etap `probe`), a gwint musi zazębiać się z częścią, w którą śruba wchodzi (etap `mesh`).

**Celowo nie zamodelowane (zapisane w manifeście jako `pending_systems`):** płaszcz wodny głowicy, przewody i węże,
część wspornikowa obudowy pompy cieczy pod osprzęt (COOL); EGR, turbosprężarka, wspornik kanału
dolotowego, chłodnica powietrza, filtr powietrza (AIRX); szyna paliwowa z przewodami (FUEL); alternator z pompą
podciśnienia, rozrusznik, czujniki (ELEC); napęd osprzętu, pompa wspomagania, sprężarka klimatyzacji, łapy silnika. Wcześniejsze obwiednie
tych zespołów usunięto, bo nie odpowiadały budowie części.

**Statusy QA typów części: 226 D, 2 C, brak A i B.** Średnica cylindra i skok są potwierdzone (B), ale kształty
i większość wymiarów części to założenia rekonstrukcyjne – nie ma legalnie dostępnych rysunków producenta.

## Kontrola złożenia (`check_interference.py`, ok. 8 min na 4 rdzeniach)

| Etap | Co sprawdza | Ostatni wynik |
|---|---|---|
| budowa brył | każda bryła poprawna w OpenCascade i bez szczelin na krawędziach (największa tolerancja krawędzi ≤ 0,01 mm) | 0 niepoprawnych, 0 szczelin ponad próg (228 typów części) |
| `static` | wszystkie pary instancji niezadeklarowane jako złączone (z wstępnym odrzuceniem po gabarytach) w położeniu θ = 0; część wspólna > 0,5 mm³ = kolizja | 0 kolizji (1 778 par) |
| `probe` | rdzeń trzpienia każdej śruby/szpilki/korka (walec 0,8·d) musi leżeć w otworach – wykrywa za długie śruby i przesunięte otwory | 0 niezgodności (182 złącza) |
| `mates` | pary złączone bez gwintu (łożyska, wciski, uszczelki, węże na króćcach, pasek–koło) na bryłach CAD; dozwolone tylko zamierzone dociski wypisane w kodzie z górną granicą objętości (pasek na kole, warga uszczelniacza zaworu, ściśnięta guma) | 0 niezamierzonych części wspólnych (202 pary) |
| `moving` | wał, tłoki, korbowody, rolki 0…330°, zawory i popychacze 0…690° co 30° oraz GMP przepłukania −15…+15° | 0 kolizji (10 012 par w 60 położeniach; to samo położenie względne liczone raz) |
| `mesh` | druga metoda (siatki 0,02 mm, `mesh_check.py`): wszystkie pary z etapów `static`, `mates` i `moving` jeszcze raz, do tego łby śrub względem części złączonych i zazębienie gwintu każdej śruby; część wspólna > 0,5 mm³ o średniej grubości > 0,12 mm = błąd | 0 kolizji (2 444 pary i 6 729 położeń ruchu); 182 z 182 złączy trafia w gwint |
| `walls` | minimalne ścianki w głowicy między wnękami (kanały, gniazda zaworów i popychaczy, prowadnice, otwory wtryskiwaczy, świec, śrub) oraz w bloku między płaszczem wodnym a cylindrami, gwintami, kanałami oleju, gniazdami i obrysem zewnętrznym, a także gwinty obudowy pompy cieczy względem spływu oleju i gwintu śruby głowicy; błąd < 1,5 mm, uwaga < 2,5 mm | 769 par, 0 błędów; głowica: najcieńsza 2,106 mm (PORT.1.IN – HBOLT.4), 12 uwag 2,106–2,256 mm; blok: najcieńsza 2,625 mm (JACKET – HEADFEED) |

Sprężyna zaworu: najmniejsza długość pracy 29,0 mm, długość zblokowana 27,0 mm – zapas 2,0 mm.
Raport ma skrót źródeł (`source_sha256`); test projektu odrzuca raport niezgodny z bieżącymi plikami.
Brak kolizji oznacza spójność modelu rekonstrukcyjnego, **nie** zgodność z rysunkami producenta.

Do 23.12.2026 kontrola pomijała pary zadeklarowane jako złączone (641), więc wynik „0 kolizji” ich nie obejmował. Audyt drugą metodą
znalazł tam rzeczywiste błędy; są poprawione, a etapy `mates` i `mesh` zostały w kontroli na stałe:

* przewód dolotowy zachodził na ucho przedniej śruby osłony (989 mm³) – krótszy odcinek na króćcu (34 → 20 mm);
* śruba 3 obudowy pompy cieczy przechodziła przez ściankę komory (727 mm³) – śruby poza obrysem komory, dodana łapa; pierwsza wersja
  tej poprawki przebijała gwintem płaszcz wodny bloku, co wykrył etap `walls` – dodany nadlew ⌀18, zostaje 5,0 mm ścianki;
* łby śrub korbowodów wcinały się w pierścień stopy (8 × ok. 60 mm³) – podtoczenie ⌀17;
* łeb wkrętu płyty tylnej stał na przetłoczeniu, a stożki 4 wkrętów wchodziły w blok bez pogłębień;
* kołnierz śruby osłony tylnego paska wcinał się w ściankę, króciec filtra oleju – w pełny materiał filtra, świece żarowe nie miały
  w głowicy gniazda stożkowego, sprężyna zaworu redukcyjnego była o 0,1 mm za długa;
* śruba 1 tylnego uszczelniacza trafiała w założony otwór obudowy sprzęgła i nie miała gwintu – rozstaw obrócony o 36°; trzy z czterech
  założonych otworów M12 obudowy sprzęgła leżały w obrysie koła zamachowego, więc zostały dwa górne (prawdziwe położenia nieznane);
* korki, czujniki oleju, króciec filtra, króćce pompy wtryskowej i nakrętki przewodów miały gładkie walce – teraz mają gwinty.

Ponowny import plików STEP (test projektu) wykrył dwie bryły ze szczelinami na krawędziach, które OpenCascade uznawał za poprawne:
osłona silnika 0,88 mm (naroże płytkiego pola; wierzch osłony był splajnem falującym do 0,4 mm, teraz jest płaszczyzną) i kolektor
dolotowy 0,04 mm (zarys kanału z łuków niestycznych, teraz łuki są styczne). Pomiar szczelin jest odtąd częścią kontroli.

Błędy konstrukcyjne znalezione wcześniej etapami `static`, `probe`, `moving` i `walls` i poprawione w modelu (wszystkie wartości nadal D):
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
Po przebudowie głowicy na układ W-D-D-W-W-D-D-W: gwint króćca wylotu cieczy przecinał otwór wtryskiwacza 4
(ścianka 0 mm – króciec przesunięty z x = 168 na x = 183 mm, ścianka 3,9 mm), a kołnierz króćca odstawał 3 mm od
przylgi (położenie liczone od szerokości bloku zamiast głowicy).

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

* łożyska główne: rysunek bloku w katalogu JLR (LB0104) pokazuje 5 pokryw po 2 śruby, czyli 10 śrub (C –
  interpretacja rysunku); katalog Rimmer podaje 8 śrub (BDU1934L) i 8 kołków – różnica w ilości niewyjaśniona;
* rozbieżności i niejasności w katalogu Rimmer 2017 (pozycje oznaczone filtrem jako pasujące):
  * LFH100160L występuje dwa razy (str. 21 „bolt, crankshaft pulley”, str. 22 „bolt, crankshaft gear”) – model
    przyjmuje jedną śrubę mocującą koło pasowe i koło zębate;
  * LQX100120L (korek termostatu oleju) i LRH100000L (podkładka) występują na str. 22 i 34 – model ma po 1 szt.;
  * MSP101070/MSP101080 („pipe assembly, fuel rail feed to RH/LH injectors”, str. 44): w katalogu JLR (rysunek
    LB0141) to dwa zestawy przewodów wysokiego ciśnienia od pompy do wtryskiwaczy (prawy i lewy). Model ma 4 przewody
    przypisane do tych numerów po 2 szt.; przebieg – D. PEP103060 („fuel rail ass’y, feed and return”) to według
    tego samego rysunku szyna zasilania i powrotu niskiego ciśnienia – jeszcze niezamodelowana;
  * LPY100100 („adaptor, oil drain”, str. 22): w katalogu JLR leży w grupie miski olejowej (rysunek EABYDA1A).
    Prawdopodobnie przyłącza spływ oleju z turbosprężarki do miski (interpretacja, C/D). Otwór powrotu w ścianie
    bloku jest założeniem i może być błędny – do sprawdzenia przy turbosprężarce;
* pompa cieczy – zamodelowana jako interpretacja (D). Pewne (B, katalog): numery i skład zespołu – pompa
  PEB102420L, komplet pierścieni D PFQ10001L, pierścień noska ERR6711 („'O' ring, water pump nose”), pokrywa tylna
  PEN100440L na 5 śrubach 4378449, obudowa ze wspornikiem ERR6249 (z klimatyzacją; bez – ERR6641L) z 2 kołkami
  ERR3286 („dowel, steering pump locating”, w komplecie z obudową). Źródła wtórne (C): sprzedawcy opisują ERR6711
  jako pierścień pompy wody silnika 2.0 L-Series i zespołów pompa wspomagania/pompa wody Td5
  ([LR Direct](https://www.lrdirect.com/err6711-ring-sealmng)); ⌀ wirnika 66 mm podają opisy części zamiennych
  widoczne w wynikach wyszukiwania (strony sklepu zwracały HTTP 403 – nie odczytano ich), inne opisy podają 85,5 mm
  – rozbieżność nierozstrzygnięta; fragmenty wpisów na forach w wynikach wyszukiwania (strony niedostępne): pompa
  cieczy „ukryta za pompą wspomagania”, dostęp wymaga zdjęcia alternatora, za kołem pasowym pompy wspomagania jest
  5 śrub. Założenia (D): położenie na bloku (przód, strona −Y – przeciwna kolektorom, oś równoległa do wału – w wolnej przestrzeni
  modelu), napęd od wałka pompy wspomagania przez sprzęgło noska, przepływ (króciec pokrywy → wirnik → okna
  kołnierza → komora obudowy → przelot ⌀12 do płaszcza bloku), liczba i miejsca pierścieni D, 3 śruby M8×20 obudowy
  (katalog nie wymienia mocowania obudowy do bloku), 5 gwintów M8 pod pompę wspomagania, wszystkie wymiary. Część
  wspornikowa obudowy (ramię pod osprzęt) – kształt nieznany, niezamodelowana. Położenie zespołu zmienia się
  parametrami `WPUMP_AXIS` i `WP_*` w `engine_layout.py` (np. po otrzymaniu zdjęć komory silnika);
* numery występujące w kilku pozycjach katalogu (np. 4378449: pokrywa pompy cieczy ×5 i pokrywy chłodnicy oleju ×6;
  FS106205L: osłony rozrządu przód górna ×4, przód dolna ×3, tył ×6) – egzemplarz modelu jest przypisany do właściwej
  pozycji opisem użycia (`bom_use` w `assembly.py`; przy niejednoznacznym opisie budowa kończy się błędem). Test
  `test_fastener_bom_items_not_overused` sprawdza, że żadna pozycja złącza nie ma więcej egzemplarzy niż ilość
  w katalogu (wyjątek: śruby i kołki pokryw łożysk głównych – wyżej);
* części zależne od numeru silnika (punkt zmiany 17N000186/17N000187): pasek 114 zębów (LHN100610) lub 112 zębów
  (LHN100760), 3 lub 4 świece żarowe, śruba napinacza M8 lub M10. Model pokazuje wariant od 17N000187 (4 świece,
  pasek LHN100760) – to założenie (D);
* położenie końcówki wtryskiwacza i świecy, ścianka gniazd zaworów, przebieg kanałów, średnica podziałowa śrub
  koła zamachowego, promień przeciwciężarów i luz osiowy wału zostały dobrane tak, by złożenie było spójne
  (kontrola powyżej) – to założenia D, nie wymiary fabryczne;
* **strony silnika (C):** oba kolektory i turbosprężarka są z **tyłu** (+Y, od przegrody), a pompa wtryskowa,
  wtryskiwacze, świece i wylot cieczy z **przodu** (−Y, od chłodnicy). Dowody:
  * uszczelka LKJ100790 jest wspólna dla dolotu i wydechu (JLR Classic: „Gasket-inlet manifold”, rysunek LB0108)
    i ma 8 otworów w kolejności małe-duże-duże-małe-małe-duże-duże-małe (rysunek i zdjęcie sprzedawcy) → zawory
    W-D-D-W-W-D-D-W;
  * rysunek głowicy LB0011: skośne podstawy wtryskiwaczy i wnęki świec po stronie przeciwnej do kolektorów; cztery
    półokrągłe wycięcia na tej samej krawędzi uszczelki pokrywy LVP100400;
  * fragment fabrycznego opisu przytoczony na forum LandyZone („The fuel injection pump is a vane type pump, which is
    located on the front of the engine”,
    [wątek](https://www.landyzone.co.uk/land-rover/1999-freelander-2-0-di-power-loss.335373/)) i opis położenia
    turbosprężarki i EGR z tyłu ([wątek](https://landyzone.co.uk/land-rover/need-some-knowledge-about-fl1.395710));
  * zdjęcie komory silnika od właściciela (prywatne, nie ma go w repozytorium).
  Wysokości i przekroje kanałów, rozmieszczenie 12 gwintów, kąty wtryskiwaczy (12° ku przodowi) i świec (50° ku
  przodowi) – D;
* **góra silnika według zdjęcia właściciela (2026-12-22).** Osłona, przewód dolotowy, przewód odpowietrzenia, zawór
  podciśnienia i uchwyt bagnetu mają położenie i proporcje odczytane z jednego zdjęcia zrobionego pod kątem;
  skala przyjęta z rozstawu wkrętów osłony – dokładność szacowana na ±15–20 mm (D). Do sprawdzenia miarką:
  szerokość i głębokość osłony, odległość otworu z żółtym elementem od krawędzi. Nie potwierdzone:
  * czy żółty element w otworze osłony to uchwyt bagnetu (tak przyjęto), a korek wlewu jest pod osłoną;
  * czy dwuczęściowy przewód dolotowy w samochodzie właściciela jest fabryczny – katalog JLR podaje dla L-Series
    jeden przewód (PNH101470 do VIN XA640925, PNH101720 od XA640926); model kończy go na pierwszej opasce;
* **kształty z rysunków i zdjęć (C), wymiary D:** kolektor dolotowy i kanał – zdjęcia sprzedawców i rysunek LB0108;
  uszczelka WAL100120 – proporcje ze zdjęcia, skala z założonego otworu ⌀9; rurka bagnetu – rysunek EABYDA1A i zdjęcie
  silnika z [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:L_Series.jpg) (domena publiczna); żółty korek
  LQC100270L – to samo zdjęcie (katalog JLR podaje też czarny LQC100190L; wariant zależy od numeru silnika);
* **kolektor wydechowy ERR6154 (układ C, wymiary D).** Kształt odczytano z rysunku JLR EABYHC1A; rysunek jest odwrócony
  „do góry nogami”, a skalę daje rozstaw skrajnych okien na uszczelce LKJ100790 (326 mm). Szacowana dokładność to
  ±2–3 mm w płaszczyźnie kołnierzy i ±10 mm w głębokości. Nie potwierdzone:
  * położenie środkowej pary okien – na rysunku kolektora jest przesunięte o 8,5 mm względem uszczelki; przyjęto uszczelkę;
  * pochylenie kołnierza turbosprężarki (w modelu poziomy) i układ jego trzech śrub;
  * do czego służą dwie listwy z otworami na wprost śrub dolotu i dwie półki przy skrajnych kołnierzach;
  * krawędź półki odsunięto o 3 mm od rysunku, bo w modelu dotykała nadlewu śruby kolektora dolotowego;
* **uszczelki jako źródło wymiarów (C):** rozstaw cylindrów 93 mm z 3 zdjęć uszczelek pod głowicę (92,46–93,00 mm
  przy średnicy otworów 85,5 mm, [Ajusa 10101510](https://spareto.com/products/ajusa-gasket-cylinder-head/10101510):
  420 × 152 × 1,2 mm), obrys głowicy i położenie wtryskiwaczy z uszczelek
  ([LVB100920](https://rimmerbros.com/Item--i-LVB100920), [LVP100400](https://www.lrdirect.com/lvp100400-gasket-rocker));
  błąd odczytu zdjęć ok. ±1–2 mm;
* **odrzucone rysunki:** LB0041 („Engine Stripped”), LB0042 („Engine Short”) i LB0012A z tego samego katalogu nie
  przedstawiają silnika L-Series: LB0041 ma 4 wyloty kanałów i 8 szpilek (uszczelka LKJ100790 ma 8 otworów), tłoki na
  LB0042 mają po 4 wybrania zaworów. Króciec wylotu cieczy, ucho do podnoszenia i bagnet ustawione wcześniej na ich
  podstawie zostały przestawione. Dla tego silnika obowiązują m.in. LB0104 (blok), LB0011 (głowica), LB0008a
  (pokrywy), LB0108 (kolektor dolotowy), EABYHC1A (kolektor wydechowy), LB0141 (wtryskiwacze), LB0038A (pompa cieczy
  z króćcem wylotu), LB0069A (turbosprężarka), EABYDA1A (miska i bagnet);
* momenty dokręcania, luzy, masy części: E.

## Przebudowa

```
python ENGINE/cad/check_interference.py      # kontrola złożenia → raport (ok. 8 min, 4 procesy; wymaga pip install manifold3d)
python ENGINE/cad/build_engine.py            # GLB + manifest (bryły z pamięci podręcznej BREP)
python ENGINE/cad/build_engine.py --step     # dodatkowo lokalne pliki STEP (MODELS_3D/engine_l_series/step/)
python ENGINE/sim/kinematics.py --rpm 4000 --plot
python DATABASE/tools/build_all.py           # cały łańcuch: katalog → BOM → kontrola → CAD → baza → dokumentacja
```
