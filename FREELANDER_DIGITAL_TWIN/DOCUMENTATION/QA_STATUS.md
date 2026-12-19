# Status QA (A–E) – stan rekonstrukcji

> Plik generowany: `python DATABASE/tools/gen_docs.py`. Nie edytuj ręcznie.

Zasada: status części = najsłabszy status wymiarów użytych do jej geometrii. **Żadna część nie ma statusu A** – nie posiadamy legalnej dokumentacji fabrycznej z wymiarami (np. LRL0157ENG). Numery części i ilości z katalogu mają status B (katalog części z numerami LR), ale geometria jest założeniem (D).

## Model CAD silnika L-Series

Typy części: **56**, instancje w złożeniu: **191**, zespoły demontażowe: **73**.

| Status | Typów części |
|---|---|
| A | 0 |
| B | 0 |
| C | 0 |
| D | 56 |
| E | 0 |

| Część (CAD) | Nazwa | Nr części | Status | Uzasadnienie | Materiał (status) | Funkcja (status) |
|---|---|---|---|---|---|---|
| `cyl_block` | Blok cylindrów | LCF104180 | **D** | Średnica cylindrów 84,5 mm (B); rozstaw, gabaryty, przegrody i kanały – założenia (D). | cast_iron (C) | C |
| `main_cap` | Pokrywa łożyska głównego | — | **D** | Liczba i kształt pokryw – założenie (D). Katalog: 8 śrub BDU1934L i 8 kołków 12H4547 – układ niepotwierdzony. | cast_iron (D) | C |
| `main_shell` | Panewka łożyska głównego (połówka) | LEB101060L | **D** | Kompletny zestaw panewek LEB101060L (B); wymiary panewek – założenia (D). | bearing (D) | C |
| `crankshaft` | Wał korbowy | LEF101290L | **D** | Skok 88,9 mm → promień wykorbienia 44,45 mm (B); fazy czopów z kolejności zapłonu (C); średnice/szerokości czopów i przeciwwagi – założenia (D). | steel (D) | C |
| `flywheel` | Koło zamachowe z wieńcem | ERR6745L | **D** | Numer ERR6745L (B); średnica i grubość – założenia (D). | cast_iron (D) | C |
| `piston` | Tłok (z komorą spalania) | LFL104750L | **D** | Średnica nominalna = otwór 84,5 mm − luz (B/D); wysokości, komora, rowki – założenia (D). | aluminium (D) | C |
| `piston_ring_1` | Pierścień tłokowy 1 | LFP101751L | **D** | Zestaw pierścieni LFP101751L (B); liczba (C) i przekroje (D). | steel (D) | C |
| `piston_ring_2` | Pierścień tłokowy 2 | LFP101751L | **D** | Zestaw pierścieni LFP101751L (B); liczba (C) i przekroje (D). | steel (D) | C |
| `piston_ring_3` | Pierścień tłokowy 3 | LFP101751L | **D** | Zestaw pierścieni LFP101751L (B); liczba (C) i przekroje (D). | steel (D) | C |
| `gudgeon_pin` | Sworzeń tłokowy | — | **D** | Brak osobnego numeru w katalogu (prawdopodobnie w zestawie tłoka – niepotwierdzone); wymiary D. | steel (D) | C |
| `pin_circlip` | Pierścień osadczy sworznia | LFN10006L | **D** | Numer i ilość 8 szt. (B); wymiary D. | steel (D) | C |
| `conrod` | Korbowód | ERR6953 | **D** | Numer i ilość 4 (B); długość 145 mm i przekroje – założenia (D). | steel (D) | C |
| `conrod_cap` | Pokrywa stopy korbowodu | ERR6953 | **D** | Część zespołu korbowodu ERR6953; wymiary D. | steel (D) | C |
| `small_end_bush` | Tulejka główki korbowodu | ERR6978 | **D** | Numer i ilość 4 (B); wymiary D. | bearing (D) | C |
| `bigend_shell` | Panewka korbowodowa (połówka) | ERR6376 | **D** | Numer i ilość 8 (B); wymiary D. | bearing (D) | C |
| `rod_bolt` | Śruba korbowodu | ERR6954L | **D** | Numer i ilość 8 (B); gwint i długość nieznane (D). | steel (D) | C |
| `rod_nut` | Nakrętka korbowodu | CAM6263L | **D** | Numer i ilość 8 (B); wymiary D. | steel (D) | C |
| `head_gasket` | Uszczelka pod głowicę | LVB100920 | **D** | Katalog: 3 grubości 1,05/1,20/1,35 mm (B) – dobór wg wystawania tłoków; przyjęto 1,20 mm (D). | composite (D) | C |
| `cyl_head` | Głowica cylindrów (z nośnikiem wałka) | LDF107830L | **D** | Numer LDF107830L (B); bryła, kanały i wysokość – założenia (D). | aluminium (C) | C |
| `head_bolt` | Śruba głowicy | LDG100040L | **D** | Numer i ilość 10 (B); średnica, długość i rozmieszczenie – założenia (D). | steel (D) | C |
| `camshaft` | Wałek rozrządu | LGC105230L | **D** | Numer LGC105230L (B); 8 krzywek (B); profile, fazy i czopy – założenia (D). | cast_iron (D) | C |
| `tappet` | Popychacz hydrauliczny | LGR100340L | **D** | Numer i ilość 8 (B); wymiary D. | steel (D) | C |
| `valve_inlet` | Zawór dolotowy | LGH100990L | **D** | Numer i ilość 4 (B); wymiary D. | steel (D) | C |
| `valve_exhaust` | Zawór wydechowy | LGH100980L | **D** | Numer i ilość 4 (B); wymiary D. | steel (D) | C |
| `valve_spring` | Sprężyna zaworu | LGL100430L | **D** | Numer i ilość 8 (B); wymiary D. | steel (D) | C |
| `spring_cap` | Talerzyk sprężyny | LJC100130L | **D** | Numer i ilość 8 (B); wymiary D. | steel (D) | C |
| `valve_collet` | Klin zaworu (połówka) | WAM2578L | **D** | Numer i ilość 16 (B); wymiary D. | steel (D) | C |
| `valve_guide` | Prowadnica zaworu | LGJ100510L | **D** | Numer i ilość 8 (B); wymiary D. | cast_iron (D) | C |
| `seat_insert_in` | Gniazdo zaworu dolotowego | LGK101070L | **D** | Numer i ilość 4 (B); wymiary D. | steel (D) | C |
| `seat_insert_ex` | Gniazdo zaworu wydechowego | LGK101080L | **D** | Numer i ilość 4 (B); wymiary D. | steel (D) | C |
| `cam_cover` | Pokrywa wałka rozrządu | LDR102190L | **D** | Numer LDR102190L (B); kształt – założenie (D); materiał – założenie (D). | aluminium (D) | C |
| `engine_cover` | Osłona silnika (wygłuszająca) | ERR5558 | **D** | Numer ERR5558 (B); kształt – założenie (D). | plastic (D) | C |
| `crank_gear` | Koło zębate wału (rozrząd przedni) | LHH100670 | **D** | Numer LHH100670 (B); średnica – założenie (D). | steel (D) | C |
| `cam_gear` | Koło zębate wałka rozrządu (przednie) | LHB101610 | **D** | Numer LHB101610 (B); przełożenie 2:1 (B); średnica – założenie (D). | steel (D) | C |
| `tensioner` | Napinacz paska rozrządu (przód) | LHP100840 | **D** | Numer LHP100840 (B); położenie i średnica – założenia (D). | steel (D) | C |
| `idler` | Rolka prowadząca paska rozrządu | LHV100160 | **D** | Numer LHV100160 (B); położenie i średnica – założenia (D). | steel (D) | C |
| `timing_belt_front` | Pasek rozrządu przedni | LHN100760 | **D** | Numery i punkt zmiany (B): 114 zębów LHN100610 do nr silnika 17N000186, 112 zębów LHN100760 od 17N000187. Model: wariant od 17N000187 – ZAŁOŻENIE (D) przyjęte dla spójności z 4 świecami żarowymi (ten sam punkt zmiany); rozstrzygnie numer silnika właściciela. Kształt = obwiednia kół (D). | rubber (D) | C |
| `crank_damper` | Koło pasowe z tłumikiem drgań | LHG100740 | **D** | Numer LHG100740 (B); wymiary – założenia (D). | cast_iron (D) | C |
| `timing_cover_upper` | Osłona rozrządu zewn. górna | LJR104550L | **D** | Numer LJR104550L (B); kształt – założenie (D). | plastic (D) | C |
| `timing_cover_lower` | Osłona rozrządu zewn. dolna | ERR6147L | **D** | Numer ERR6147L (B); kształt – założenie (D). | plastic (D) | C |
| `cam_gear_rear` | Koło wałka rozrządu (pasek tylny) | LXX100010L | **D** | Numer LXX100010L (B); średnica – założenie (D). | steel (D) | C |
| `pump_gear` | Koło pompy wtryskowej | MVE100100 | **D** | Numer MVE100100 (B); pompa obraca się z prędkością wałka rozrządu (B dla R4 z pompą rozdzielaczową); średnica D. | steel (D) | C |
| `timing_belt_rear` | Pasek rozrządu tylny (napęd pompy) | MVF100040 | **D** | Numer MVF100040 (B); kształt = obwiednia kół (D). | rubber (D) | C |
| `injection_pump` | Pompa wtryskowa (obwiednia) | ERR5634E | **D** | Numer wymiany ERR5634E (B); typ Bosch VP37 (C, specs.json:eng.injection_pump); bryła = obwiednia (D). | aluminium (D) | C |
| `injector` | Wtryskiwacz | MSC100620 | **D** | MSC100620 ×3 (bez przewodu) + MSC100610 ×1 (z przewodem – „with flylead”) (B); położenie i kształt – założenia (D). | steel (D) | C |
| `glow_plug` | Świeca żarowa | NCC100050L | **D** | Numer NCC100050L, 3 lub 4 szt. zależnie od nr silnika (B); model: 4 szt. = wariant od 17N000187 – ZAŁOŻENIE (D), spójne z paskiem LHN100760; położenie i kształt – założenia (D). | steel (D) | C |
| `oil_sump` | Miska olejowa | LSB102490 | **D** | Numer LSB102490 (B); kształt i głębokość – założenia (D). | steel (D) | C |
| `oil_strainer` | Smok olejowy z rurą | ERR6229 | **D** | Numer ERR6229 (B); kształt – założenie (D). | steel (D) | C |
| `oil_pump` | Pompa oleju (obwiednia) | LPF101200 | **D** | Numer LPF101200 (B); położenie i bryła – założenia (D). | aluminium (D) | C |
| `oil_filter` | Filtr oleju | ERR5542 | **D** | Numer ERR5542 (B); wymiary – założenie (D). | steel (D) | C |
| `water_pump` | Pompa wody (obwiednia) | PEB102420L | **D** | Numer PEB102420L (B); położenie i bryła – założenia (D). | aluminium (D) | C |
| `turbo` | Turbosprężarka (obwiednia) | PMF100490 | **D** | Numer PMF100490 (B); typ Garrett GT15 (C, specs.json:eng.turbo); bryła i położenie – założenia (D). | cast_iron (D) | C |
| `exhaust_manifold` | Kolektor wydechowy (obwiednia) | ERR6154 | **D** | Numer ERR6154 (B); kształt – założenie (D); strona wydechu (-Y) – założenie (D). | cast_iron (D) | C |
| `inlet_manifold` | Kolektor dolotowy (obwiednia) | LKB106700L | **D** | Numer LKB106700L (B); kształt – założenie (D). | aluminium (D) | C |
| `alternator` | Alternator z pompą podciśnienia (obwiednia) | YLE102080 | **D** | Numer YLE102080 – alternator zintegrowany z pompą podciśnienia (B); bryła i położenie – założenia (D). | aluminium (D) | C |
| `starter` | Rozrusznik (obwiednia) | NAD100580 | **D** | Numer NAD100580 (B); bryła i położenie – założenia (D). | steel_dark (D) | C |

Procedury demontażu: wszystkie **D** – kolejność wynika z geometrii modelu i logiki konstrukcji; wymaga weryfikacji z instrukcją LRL0157ENG. Momenty dokręcania: **E** (brak danych).

Materiały: klasa materiału bloku (żeliwo) i głowicy (stop aluminium) – **C** (Wikipedia); pozostałe – **D**. Właściwości fizyczne (gęstość, wytrzymałość) – **E** dla wszystkich (gatunki nieustalone), dlatego nie podajemy mas części.

## Lista części silnika (BOM z katalogu)

Pozycji: **341**. Dopasowanie do egzemplarza:

| Dopasowanie | Pozycji |
|---|---|
| needs_engine_no | 9 |
| option_unknown | 1 |
| yes | 331 |

| Status QA | Pozycji |
|---|---|
| D | 52 |
| E | 289 |

## Lista części całego pojazdu (lokalna – nie jest publikowana w repozytorium)

Pozycji: **2770** w 28 systemach. Pochodzi z katalogu Rimmer Bros (prawa autorskie – plik pozostaje lokalnie, generuje go `DATABASE/tools/build_all.py`).

| Nr | System | Pozycji | pasuje | wymaga VIN | wymaga nr silnika | opcja niepotwierdzona | niejednoznaczne |
|---|---|---|---|---|---|---|---|
| 1 | Nadwozie i konstrukcja (BODY) | 275 | 272 | 0 | 0 | 3 | 0 |
| 2 | Silnik L-Series (ENG) | 106 | 101 | 0 | 5 | 0 | 0 |
| 3 | Układ paliwowy (FUEL) | 46 | 45 | 0 | 0 | 1 | 0 |
| 4 | Układ smarowania (LUB) | 37 | 37 | 0 | 0 | 0 | 0 |
| 5 | Układ chłodzenia (COOL) | 25 | 25 | 0 | 0 | 0 | 0 |
| 6 | Dolot i wydech (AIRX) | 36 | 36 | 0 | 0 | 0 | 0 |
| 7 | Sprzęgło (CLU) | 22 | 22 | 0 | 0 | 0 | 0 |
| 8 | Skrzynia biegów (GBX) | 70 | 66 | 0 | 0 | 4 | 0 |
| 9 | Układ IRD (IRD) | 8 | 8 | 0 | 0 | 0 | 0 |
| 10 | Wał napędowy (PROP) | 7 | 7 | 0 | 0 | 0 | 0 |
| 11 | Przedni układ napędowy (FDRV) | 13 | 3 | 0 | 0 | 0 | 10 |
| 12 | Tylny układ napędowy (RDRV) | 25 | 25 | 0 | 0 | 0 | 0 |
| 13 | Zawieszenie przednie (FSUS) | 19 | 19 | 0 | 0 | 0 | 0 |
| 14 | Zawieszenie tylne (RSUS) | 13 | 13 | 0 | 0 | 0 | 0 |
| 15 | Układ kierowniczy (STR) | 47 | 37 | 0 | 0 | 10 | 0 |
| 16 | Układ hamulcowy (BRK) | 78 | 78 | 0 | 0 | 0 | 0 |
| 17 | ABS (ABS) | 5 | 5 | 0 | 0 | 0 | 0 |
| 18 | Instalacja elektryczna (ELEC) | 335 | 276 | 0 | 0 | 59 | 0 |
| 19 | Klimatyzacja (AC) | 30 | 28 | 2 | 0 | 0 | 0 |
| 20 | Ogrzewanie i wentylacja (HVAC) | 7 | 7 | 0 | 0 | 0 | 0 |
| 21 | Wnętrze (INT) | 353 | 297 | 6 | 0 | 50 | 0 |
| 22 | Drzwi i zamki (DOOR) | 152 | 150 | 0 | 0 | 2 | 0 |
| 23 | Szyby i mechanizmy szyb (GLASS) | 57 | 57 | 0 | 0 | 0 | 0 |
| 24 | Szyberdach (SUNR) | 22 | 22 | 0 | 0 | 0 | 0 |
| 25 | Oświetlenie (LAMP) | 62 | 52 | 0 | 0 | 10 | 0 |
| 26 | Koła i ogumienie (WHL) | 85 | 44 | 0 | 0 | 41 | 0 |
| 27 | Elementy mocujące (FAST) | 643 | 624 | 0 | 4 | 12 | 3 |
| 28 | Uszczelki, łożyska, tuleje i drobne elementy (SEAL) | 192 | 192 | 0 | 0 | 0 | 0 |

Wszystkie pozycje BOM pojazdu poza silnikiem mają status QA **E** (brak geometrii); pozycje powiązane z modelem CAD silnika (liczba: 52) mają status **D**.
