# Status QA (A–E) – stan rekonstrukcji

> Plik generowany: `python DATABASE/tools/gen_docs.py`. Nie edytuj ręcznie.

Zasada: status części = najsłabszy status wymiarów użytych do jej geometrii. **Żadna część nie ma statusu A** – nie posiadamy legalnej dokumentacji fabrycznej z wymiarami (np. LRL0157ENG). Numery części i ilości z katalogu mają status B (katalog części z numerami LR), ale geometria jest założeniem (D).

## Model CAD silnika L-Series

Typy części: **228**, instancje w złożeniu: **567**, zespoły demontażowe: **136**.

| Status | Typów części |
|---|---|
| A | 0 |
| B | 0 |
| C | 2 |
| D | 226 |
| E | 0 |

| Część (CAD) | Nazwa | Nr części | Status | Uzasadnienie | Materiał (status) | Funkcja (status) |
|---|---|---|---|---|---|---|
| `cyl_block` | Blok cylindrów | LCF104180 | **D** | Średnica cylindrów 84,5 mm (B); skok 88,9 mm (B); skrzynia korbowa z obwiedni ruchu korbowodów i przeciwwag (+3,5 mm); kanały oleju, gniazda i otwory złączy – układ i wymiary D. Płaszcz wodny (cylindry syjamskie, kolumny śrub głowicy, przeloty do 7 zaślepek rdzeni) – kształt i wymiary D, ścianki sprawdzane automatycznie. | cast_iron (C) | C |
| `gallery_ball` | Kulka zaślepiająca wiercenie zasilania łożyska ⌀8 | — | **D** | Średnica 8 mm dobrana do pogłębienia wiercenia (D). | steel (D) | C |
| `core_plug_side` | Zaślepka rdzenia miseczkowa ⌀35 | 37D2260L | **D** | Liczba 6 (B, katalog); średnica i położenie – D. | steel (D) | C |
| `core_plug_rear` | Zaślepka rdzenia tylna ⌀30 | ERR6164 | **D** | Numer (B); średnica i położenie – D. | steel (D) | C |
| `gallery_plug_rear` | Korek kanału olejowego M16×1,5 (gniazdo 8) | LYQ100120L | **D** | Numer (B); gwint M16×1,5 i długość – D. | steel (D) | C |
| `oil_restrictor` | Dławik zasilania oleju głowicy | LCL100010L | **D** | Numer (B); wymiary ⌀11×6, otwór ⌀2 – D. | steel (D) | C |
| `dowel_head` | Kołek ustalający tulejkowy ⌀14.0×16.0 (LCL100020L) | LCL100020L | **D** | Średnica dobrana do otworu w modelu, długość z głębokości gniazd – D. | steel (D) | C |
| `dowel_pump_rh` | Kołek ustalający ⌀8.0×12.0 (12H4636L) | 12H4636L | **D** | Średnica dobrana do otworu w modelu, długość z głębokości gniazd – D. | steel (D) | C |
| `dowel_pump_lh` | Kołek ustalający ⌀8.0×12.0 (LYU100300L) | LYU100300L | **D** | Średnica dobrana do otworu w modelu, długość z głębokości gniazd – D. | steel (D) | C |
| `dowel_backplate` | Kołek ustalający ⌀10.0×14.0 (CAM7824L) | CAM7824L | **D** | Średnica dobrana do otworu w modelu, długość z głębokości gniazd – D. | steel (D) | C |
| `dowel_gbx_upper` | Kołek ustalający ⌀10.0×20.0 (FRC2482) | FRC2482 | **D** | Średnica dobrana do otworu w modelu, długość z głębokości gniazd – D. | steel (D) | C |
| `dowel_gbx_lower` | Kołek ustalający ⌀14.0×22.0 (BDU1649L) | BDU1649L | **D** | Średnica dobrana do otworu w modelu, długość z głębokości gniazd – D. Położenie umowne: 103 mm od osi wału, czyli w obrysie koła zamachowego (promień 140 mm, D) – prawdziwe miejsce nieznane. | steel (D) | C |
| `main_cap` | Pokrywa łożyska głównego | — | **D** | 5 pokryw po 2 śruby – rysunek JLR LB0104 (C); kształt i wymiary – założenie (D). Katalog Rimmer: 8 śrub BDU1934L i 8 kołków 12H4547 – różnica w ilości niewyjaśniona. | cast_iron (D) | C |
| `main_cap_thrust` | Pokrywa łożyska głównego oporowego (nr 3) | — | **D** | 5 pokryw po 2 śruby – rysunek JLR LB0104 (C); kształt i wymiary – założenie (D). Katalog Rimmer: 8 śrub BDU1934L i 8 kołków 12H4547 – różnica w ilości niewyjaśniona. | cast_iron (D) | C |
| `main_cap_front` | Pokrywa łożyska głównego nr 1 (gwint wspornika smoka) | — | **D** | 5 pokryw po 2 śruby – rysunek JLR LB0104 (C); kształt i wymiary – założenie (D). Katalog Rimmer: 8 śrub BDU1934L i 8 kołków 12H4547 – różnica w ilości niewyjaśniona. | cast_iron (D) | C |
| `main_shell_upper` | Panewka główna górna (z rowkiem i otworem) | LEB101060L | **D** | Zestaw LEB101060L (B); wymiary – D. | bearing (D) | C |
| `main_shell_lower` | Panewka główna dolna | LEB101060L | **D** | Zestaw LEB101060L (B); wymiary – D. | bearing (D) | C |
| `thrust_washer` | Półpierścień oporowy wału | BHM1592L | **D** | Zestaw BHM1592L (B); grubość 2,3 mm i liczba (2 dolne) – D. | bearing (D) | C |
| `screw_bdu1934l` | Śruba z łbem sześciokątnym z kołnierzem M10.0×66.0 (BDU1934L) | BDU1934L | **D** | Gwint i długość: wymiary przyjęte z otworu w modelu (numer spoza dekodowanych rodzin). Łeb wg normy (DIN 6921 / ISO 4014/4017) – ZAŁOŻENIE (D). Wymiary niedekodowalne – M10×66 dobrane do otworów (D); katalog: 8 szt., model: 10 (5 pokryw). | steel_dark (D) | C |
| `dowel_maincap` | Kołek ustalający tulejkowy ⌀14.0×11.0 (12H4547) | 12H4547 | **D** | Średnica dobrana do otworu w modelu, długość z głębokości gniazd – D. | steel (D) | C |
| `crankshaft` | Wał korbowy | LEF101290L | **D** | Skok 88,9 mm → promień 44,45 mm (B); fazy czopów z kolejności zapłonu 1-3-4-2 (C); czopy, ramiona, przeciwwagi – D. | steel (D) | C |
| `crank_key` | Wpust koła zębatego wału | LEK100080L | **D** | Numer (B); wymiary 5×5×25 – D. | steel (D) | C |
| `dowel_flywheel` | Kołek ustalający ⌀8.0×15.0 (12H1301L) | 12H1301L | **D** | Średnica dobrana do otworu w modelu, długość z głębokości gniazd – D. | steel (D) | C |
| `flywheel` | Koło zamachowe | ERR6745L | **D** | Numer (B); średnica 280 i grubość 32 mm – D; koło impulsowe 36−2 – ZAŁOŻENIE. | cast_iron (D) | C |
| `ring_gear` | Wieniec zębaty koła zamachowego | DAM8566L | **D** | Numer (B); 118 zębów, moduł 2,5 – ZAŁOŻENIE (D). | steel (D) | C |
| `screw_lyg10012l` | Śruba z łbem sześciokątnym z kołnierzem M10.0×1.0×36.0 (LYG10012L) | LYG10012L | **D** | Gwint i długość: wymiary przyjęte z otworu w modelu (numer spoza dekodowanych rodzin). Łeb wg normy (DIN 6921 / ISO 4014/4017) – ZAŁOŻENIE (D). Rodzina LYG niedekodowalna: M10×1 (gwint w wale – model) × 36 dobrane do piasty 22 mm (D). | steel_dark (D) | C |
| `dowel_clutch` | Kołek ustalający ⌀8.0×16.0 (PSJ10001L) | PSJ10001L | **D** | Średnica dobrana do otworu w modelu, długość z głębokości gniazd – D. | steel (D) | C |
| `backplate` | Płyta tylna silnika | ERR6157 | **D** | Numer (B); blacha 2,5 mm i zarys – D. | steel (D) | C |
| `screw_cdu1346l` | Wkręt z łbem stożkowym (płaskim) M8.0×16.0 (CDU1346L) | CDU1346L | **D** | Gwint i długość: wymiary przyjęte z otworu w modelu (numer spoza dekodowanych rodzin). Łeb wg normy (DIN 6921 / ISO 4014/4017) – ZAŁOŻENIE (D). Numer niedekodowalny – M8×16 dobrane do otworów (D). | steel_dark (D) | C |
| `screw_ss106120ml` | Wkręt z łbem walcowym (gniazdo Torx) M6×12 (SS106120ML) | SS106120ML | **D** | Gwint i długość: dekoder numeru (D): analogia do rodziny FS – niepotwierdzona. Łeb wg normy (DIN 6921 / ISO 4014/4017) – ZAŁOŻENIE (D). | steel_dark (D) | C |
| `rear_seal_housing` | Obudowa tylnego uszczelniacza wału z uszczelniaczem | ERR7028 | **D** | Numer (B); wymiary – D. | aluminium (D) | C |
| `screw_fs106165l` | Śruba z łbem sześciokątnym z kołnierzem M6×16 (FS106165L) | FS106165L | **D** | Gwint i długość: dekoder numeru (C): Katalog Rimmer s.22: FS108256 = gwint M8, FS110306 = gwint M10; tytuły LR Direct: FS106106 M6×10, FS108206 M8×20, FS106127L M6×12, FS106206 M6×20, FS108126M M8×12, FS108161L M8×16, FS106125L M6×12, FS108257L M8×25; Rimmer Bros (odczyt 2026-12-22): FS110306 = M10 × 30, FS106257 = „M6 x 24” (reguła daje M6×25 – rozbieżność 1 mm). Łeb wg normy (DIN 6921 / ISO 4014/4017) – ZAŁOŻENIE (D). | steel_dark (D) | C |
| `piston` | Tłok z komorą spalania | LFL104750L | **D** | Średnica nominalna = otwór 84,5 mm − luz (B/D); wysokości, komora (wtrysk bezpośredni), rowki, wybrania zaworowe – D. | aluminium (D) | C |
| `piston_ring_1` | Pierścień uszczelniający (1.) | LFP101751L | **D** | Zestaw LFP101751L (B); liczba 3 (C); przekroje – D. | steel (D) | C |
| `piston_ring_2` | Pierścień stożkowy z hakiem (2.) | LFP101751L | **D** | Zestaw LFP101751L (B); liczba 3 (C); przekroje – D. | steel (D) | C |
| `piston_ring_3` | Pierścień zgarniający z ekspanderem (3.) | LFP101751L | **D** | Zestaw LFP101751L (B); liczba 3 (C); przekroje – D. | steel (D) | C |
| `gudgeon_pin` | Sworzeń tłokowy | — | **D** | ⌀28×70 – D. | steel (D) | C |
| `pin_circlip` | Pierścień osadczy sworznia | LFN10006L | **D** | Numer i ilość 8 (B); drut ⌀1,2 – D. | steel (D) | C |
| `conrod` | Korbowód | ERR6953 | **D** | Numer i ilość 4 (B); rozstaw osi 145 mm i przekrój dwuteowy – D. | steel (D) | C |
| `conrod_cap` | Pokrywa stopy korbowodu | ERR6953 | **D** | Część zespołu ERR6953; wymiary – D. | steel (D) | C |
| `small_end_bush` | Tulejka główki korbowodu | ERR6978 | **D** | Numer (B); wymiary – D. | bearing (D) | C |
| `bigend_shell` | Panewka korbowodowa (połówka) | ERR6376 | **D** | Numer i ilość 8 (B); wymiary – D. | bearing (D) | C |
| `rod_bolt` | Śruba korbowodu M9×1 | ERR6954L | **D** | Numer i ilość 8 (B); gwint M9×1 – D. | steel_dark (D) | C |
| `rod_nut` | Nakrętka korbowodu M9×1 | CAM6263L | **D** | Numer i ilość 8 (B); wymiary – D. | steel_dark (D) | C |
| `head_gasket` | Uszczelka pod głowicę 1,20 mm (2 otwory ID) z pierścieniami ogniowymi | LVB100920 | **D** | Numer i grubość 1,20 mm (B, katalog: 3 grubości 1,05/1,20/1,35); otwory i obrys zmierzone na zdjęciach trzech uszczelek (±1–2 mm; długość 420 mm i ⌀85,5 – katalog Ajusa 10101510: C); przeznaczenie otworów – interpretacja (D). | composite (D) | C |
| `cyl_head` | Głowica cylindrów | LDF107830L | **D** | Układ SOHC 8 zaworów (C); kształt zewnętrzny wg rysunku JLR LB0011 (kolumny śrub, wnęki wtryskiwaczy, skrzynka wylotu cieczy i blok ucha przy końcu od rozrządu – topologia C); otwory płaszczyzny wg uszczelki (C); wymiary D. Płaszcz wodny niezamodelowany (tylko komora wylotu i otwory przelotowe). | aluminium (C) | C |
| `head_bolt` | Śruba głowicy M11×1,5×225 (Torx zewnętrzny) | LDG100040L | **D** | Gwint M11×1,5 i długość 225 mm – zamienniki Reinz 14-32007-01 (C; Elring podaje 230 mm); łeb i długość gwintu – D. | steel_dark (D) | C |
| `head_core_plug` | Zaślepka rdzenia głowicy ⌀28 | LYB100430L | **D** | Numer i ilość 2 (B); średnica i położenie – D. | steel (D) | C |
| `head_plug_bolt` | Korek kanału głowicy M14×1,5 | DBM572L | **D** | Numer (B); położenie na przedniej ścianie wg rysunku LB0011 (C); gwint M14×1,5 i długość – D. | steel_dark (D) | C |
| `washer_alu1403l` | Podkładka uszczelniająca ⌀14 (aluminium) | ALU1403L | **D** | Numer (B); wymiary – D. | aluminium (D) | C |
| `dowel_carrier` | Kołek ustalający ⌀8.0×11.0 (LYU100350L) | LYU100350L | **D** | Średnica dobrana do otworu w modelu, długość z głębokości gniazd – D. | steel (D) | C |
| `cam_carrier` | Nośnik wałka rozrządu (górna połowa łożysk) | — | **D** | Kształt wg rysunku JLR LB0011 (C): ramka z mostkami łożysk, 4 wybrania na wtryskiwacze i niskie ucha od przodu, kolumny śrub na pełną wysokość od strony kolektorów; wymiary – D. | aluminium (D) | C |
| `screw_fb106075l` | Śruba z łbem sześciokątnym z kołnierzem M6×35 (FB106075L) | FB106075L | **D** | Gwint i długość: dekoder numeru (C): Katalog Rimmer s.22: FB106081L = M6 × 40 mm, FB110091L = M10 × 45 mm (cyfry długości × 5); Rimmer Bros (odczyt 2026-12-22): FB110101 = M10 × 50, FB110186 = M10 × 90 – zgodne z regułą. Łeb wg normy (DIN 6921 / ISO 4014/4017) – ZAŁOŻENIE (D). | steel_dark (D) | C |
| `camshaft` | Wałek rozrządu | LGC105230L | **D** | Fazy krzywek z kolejności zapłonu (C); promień bazowy 17,5, wznios 9 mm, czopy – D. | cast_iron (D) | C |
| `cam_seal` | Uszczelniacz wałka rozrządu 30×42×7 | LZB100271 | **D** | Zestaw LZB100271 (B); wymiary – D. | rubber (D) | C |
| `roll_pin_cam` | Kołek sprężysty ⌀5×12 koła wałka | PA112180 | **D** | Numer i ilość 2 (B); wymiary dobrane do otworów – D. | steel (D) | C |
| `valve_in` | Zawór dolotowy | LGH100990L | **C** | Grzybek, trzonek i długość z zamienników (AE V94018 / FAI EV100980 – C); kształt przejść i rowki klinów – D. | steel (D) | C |
| `seat_insert_in` | Gniazdo zaworu dolotowygo (wstawiane) | LGK101070L | **D** | Numer (B); wymiary – D. | steel (D) | C |
| `valve_ex` | Zawór wydechowy | LGH100980L | **C** | Grzybek, trzonek i długość z zamienników (AE V94018 / FAI EV100980 – C); kształt przejść i rowki klinów – D. | steel (D) | C |
| `seat_insert_ex` | Gniazdo zaworu wydechowygo (wstawiane) | LGK101080L | **D** | Numer (B); wymiary – D. | steel (D) | C |
| `valve_guide` | Prowadnica zaworu | LGJ100510L | **D** | Numer (B); wymiary – D. | steel (D) | C |
| `stem_seal` | Uszczelniacz trzonka zaworu | LJQ100680L | **D** | Numer (B); wymiary – D. | rubber (D) | C |
| `valve_spring` | Sprężyna zaworu | LGL100430L | **D** | Numer (B); wymiary – D. Wysokość montażowa 38 mm (D); przeglądarka skaluje sprężynę ze wzniosem. | steel (D) | C |
| `spring_cap` | Talerzyk sprężyny | LJC100130L | **D** | Numer (B); wymiary – D. | steel (D) | C |
| `tappet` | Popychacz hydrauliczny szklankowy | LGR100340L | **D** | Numer (B); wymiary – D. | steel (D) | C |
| `valve_collet_in` | Klin zaworu (dolot) | WAM2578L | **D** | Numer i ilość 16 (B); stożek 7°, 3 występy – D. | steel (D) | C |
| `valve_collet_ex` | Klin zaworu (wydech) | WAM2578L | **D** | Numer i ilość 16 (B); stożek 7°, 3 występy – D. | steel (D) | C |
| `cam_cover` | Pokrywa wałka rozrządu z komorą odpowietrzenia | LDR102190L | **D** | Numer (B); układ – szyjka wlewu przy końcu od rozrządu, komora odpowietrzenia z króćcem przy końcu od skrzyni – rysunek JLR LB0008a (C); otwory i obrys wg uszczelki (C); wysokości i ścianki – D. | aluminium (D) | C |
| `cam_cover_gasket` | Uszczelka pokrywy wałka | LVP100400 | **D** | Numer (B); otwory, krawędzie i 4 wycięcia na wtryskiwacze zmierzone na zdjęciach dwóch sprzedawców (zgodność ok. 1 mm, skala z rozstawu 93 mm – C); grubość 3 mm – D. | rubber (D) | C |
| `screw_fb106105l` | Śruba z łbem sześciokątnym z kołnierzem M6×50 (FB106105L) | FB106105L | **D** | Gwint i długość: dekoder numeru (C): Katalog Rimmer s.22: FB106081L = M6 × 40 mm, FB110091L = M10 × 45 mm (cyfry długości × 5); Rimmer Bros (odczyt 2026-12-22): FB110101 = M10 × 50, FB110186 = M10 × 90 – zgodne z regułą. Łeb wg normy (DIN 6921 / ISO 4014/4017) – ZAŁOŻENIE (D). | steel_dark (D) | C |
| `oil_filler_cap` | Korek wlewu oleju (żółty) z uszczelką | LQC100270L | **D** | Numer i kolor (B); 6 występów uchwytu – rysunek LB0008a i zdjęcie z domeny publicznej (C); wymiary i zamek bagnetowy – D. | plastic_yellow (D) | C |
| `engine_cover` | Osłona silnika „DIRECT INJECTION” | ERR5558 | **D** | Numer (B); kształt wg zdjęcia komory silnika właściciela i rysunku JLR LB0008a (wyższy pas środkowy, 7 rowków, napis, znak, otwór bagnetu, wycięcie na przewód dolotowy, 3 wkręty – C); wymiary z jednego ujęcia ±15–20 mm – D. | plastic (D) | C |
| `filler_grommet` | Pierścień gumowy szyjki wlewu oleju | LWY100020L | **D** | Numer (B); położenie na szyjce – rysunek LB0008a (C); wymiary – D. | rubber (D) | C |
| `screw_sn106165l` | Wkręt z łbem walcowym (gniazdo Torx) M6×16 (SN106165L) | SN106165L | **D** | Gwint i długość: dekoder numeru (D): analogia do rodziny FS – niepotwierdzona. Łeb wg normy (DIN 6921 / ISO 4014/4017) – ZAŁOŻENIE (D). | steel_dark (D) | C |
| `lifting_bracket` | Ucho do podnoszenia silnika (przednie) | ERR5726L | **D** | Numer (B); położenie na bloku głowicy przy końcu od rozrządu i 2 śruby – rysunek JLR LB0011 (C); wymiary – D. | steel (D) | C |
| `screw_sh108161p` | Śruba z łbem sześciokątnym M8×16 (SH108161P) | SH108161P | **D** | Gwint i długość: wymiary przyjęte z otworu w modelu (numer spoza dekodowanych rodzin). Łeb wg normy (DIN 6921 / ISO 4014/4017) – ZAŁOŻENIE (D). Numer i M8×16: karta katalogu JLR Classic 60393 (C). | steel_dark (D) | C |
| `crank_gear` | Koło zębate wału (22 z.) | LHH100670 | **D** | Numer (B); liczba zębów 22 i zarys – D; piasta = bieżnia uszczelniacza przedniego (D). | steel (D) | C |
| `crank_damper` | Koło pasowe wału z tłumikiem drgań | LHG100740 | **D** | Numer (B); 6 rowków PK, średnica i budowa – D. | cast_iron (D) | C |
| `crank_damper_rubber` | Pierścień gumowy tłumika | LHG100740 | **D** | Część LHG100740; wymiary – D. | rubber (D) | C |
| `crank_pulley_bolt` | Śruba koła pasowego i koła zębatego wału M14×1,5 z podkładką | LFH100160L | **D** | Numer (B; ta sama śruba mocuje koło pasowe i koło zębate); gwint M14×1,5, podkładka ⌀50 – D. | steel_dark (D) | C |
| `cam_gear` | Koło zębate wałka (44 z.) | LHB101610 | **D** | Numer (B); 44 zęby (2:1) i kształt – D. | steel (D) | C |
| `cam_gear_damper` | Tłumik koła wałka | LHG100760L | **D** | Numer (B); budowa i wymiary – D. | steel (D) | C |
| `cam_gear_damper_rubber` | Guma tłumika koła wałka | LHG100760L | **D** | Część LHG100760L; wymiary – D. | rubber (D) | C |
| `screw_fs112406` | Śruba z łbem sześciokątnym z kołnierzem M12×40 (FS112406) | FS112406 | **D** | Gwint i długość: dekoder numeru (C): Katalog Rimmer s.22: FS108256 = gwint M8, FS110306 = gwint M10; tytuły LR Direct: FS106106 M6×10, FS108206 M8×20, FS106127L M6×12, FS106206 M6×20, FS108126M M8×12, FS108161L M8×16, FS106125L M6×12, FS108257L M8×25; Rimmer Bros (odczyt 2026-12-22): FS110306 = M10 × 30, FS106257 = „M6 x 24” (reguła daje M6×25 – rozbieżność 1 mm). Łeb wg normy (DIN 6921 / ISO 4014/4017) – ZAŁOŻENIE (D). | steel_dark (D) | C |
| `screw_syg10006l` | Śruba z łbem sześciokątnym M6.0×16.0 (SYG10006L) | SYG10006L | **D** | Gwint i długość: wymiary przyjęte z otworu w modelu (numer spoza dekodowanych rodzin). Łeb wg normy (DIN 6921 / ISO 4014/4017) – ZAŁOŻENIE (D). Rodzina SYG niedekodowalna – M6×16 dobrane do gwintu w kole (D). | steel_dark (D) | C |
| `timing_belt_front` | Pasek rozrządu przedni 112 z. | LHN100760 | **D** | Numer i 112 zębów (B; katalog: 112 lub 114 zależnie od nr silnika); podziałka 9,525, szer. 30 (C); długość = zęby × podziałka (dokładnie), zarys zęba – D. | rubber (D) | C |
| `tensioner_arm` | Wahacz napinacza z czopem rolki | LHP100840 | **D** | Numer (B); kształt i wymiary – D. | steel (D) | C |
| `tensioner_sleeve` | Tulejka osi wahacza | LHP100840 | **D** | Numer (B); kształt i wymiary – D. | steel (D) | C |
| `tensioner_cup` | Miseczka sprężyny napinacza | LXQ100020L | **D** | Numer (B); kształt i wymiary – D. | steel (D) | C |
| `tensioner_spring` | Sprężyna skrętna napinacza | LHR100330L | **D** | Numer (B); kształt i wymiary – D. | steel (D) | C |
| `tensioner_pulley` | Rolka napinacza z łożyskiem | LHP100840 | **D** | Część LHP100840; łożysko 17×40×12 – D. | steel (D) | C |
| `screw_fs110306` | Śruba z łbem sześciokątnym z kołnierzem M10×30 (FS110306) | FS110306 | **D** | Gwint i długość: dekoder numeru (C): Katalog Rimmer s.22: FS108256 = gwint M8, FS110306 = gwint M10; tytuły LR Direct: FS106106 M6×10, FS108206 M8×20, FS106127L M6×12, FS106206 M6×20, FS108126M M8×12, FS108161L M8×16, FS106125L M6×12, FS108257L M8×25; Rimmer Bros (odczyt 2026-12-22): FS110306 = M10 × 30, FS106257 = „M6 x 24” (reguła daje M6×25 – rozbieżność 1 mm). Łeb wg normy (DIN 6921 / ISO 4014/4017) – ZAŁOŻENIE (D). | steel_dark (D) | C |
| `screw_fc110087ml` | Śruba z łbem sześciokątnym z kołnierzem M10.0×40.0 (FC110087ML) | FC110087ML | **D** | Gwint i długość: dekoder numeru (D): analogia do rodziny FB – niepotwierdzona. Łeb wg normy (DIN 6921 / ISO 4014/4017) – ZAŁOŻENIE (D). Długość 40 mm wg komentarza konstrukcyjnego (dekoder FC ×5 dałby 40 – D). | steel_dark (D) | C |
| `washer_wa110061l` | Podkładka M10 śruby blokującej napinacza | WA110061L | **D** | Numer (B); ISO 7089 – D. | steel (D) | C |
| `idler` | Rolka prowadząca paska rozrządu | LHV100160 | **D** | Numer (B); ⌀56, łożysko 10×30×9 – D. | steel (D) | C |
| `idler_stud` | Szpilka rolki prowadzącej M10 | LXJ100010 | **D** | Numer (B); M10, koniec wkręcany 20 mm, długość 60 – D. | steel_dark (D) | C |
| `idler_nut` | Nakrętka rolki prowadzącej M10 z kołnierzem | LXE100010L | **D** | Numer (B); EN 1661 – D. | steel_dark (D) | C |
| `timing_cover_inner_upper` | Osłona rozrządu wewnętrzna górna | LJR104570 | **D** | Numer (B); obrys = otoczka kół z luzem, zaczepy i kominki śrub – D. | plastic (D) | C |
| `timing_cover_inner_lower` | Osłona rozrządu wewnętrzna dolna | LJR104590 | **D** | Numer (B); obrys = otoczka kół z luzem, zaczepy i kominki śrub – D. | plastic (D) | C |
| `timing_cover_outer_upper` | Osłona rozrządu zewnętrzna górna | LJR104550L | **D** | Numer (B); obrys = otoczka kół z luzem, zaczepy i kominki śrub – D. | plastic (D) | C |
| `timing_cover_outer_lower` | Osłona rozrządu zewnętrzna dolna | ERR6147L | **D** | Numer (B); obrys = otoczka kół z luzem, zaczepy i kominki śrub – D. | plastic (D) | C |
| `timing_cover_plug_inner` | Zaślepka osłony wewnętrznej | EYB10009L | **D** | Numer (B); wymiary – D. | rubber (D) | C |
| `timing_cover_plug_outer` | Zaślepka osłony zewnętrznej (dostęp do śruby napinacza) | LGY100030L | **D** | Numer (B); wymiary – D. | rubber (D) | C |
| `seal_fcover_outer_upper` | Uszczelka osłony rozrządu (outer upper cover) | LJQ100490 | **D** | Numer i odcinek (B, katalog); przekrój i przebieg – D. | rubber (D) | C |
| `seal_fcover_outer_rh_upper` | Uszczelka osłony rozrządu (outer lower cover > RH upper) | LJQ101000 | **D** | Numer i odcinek (B, katalog); przekrój i przebieg – D. | rubber (D) | C |
| `seal_fcover_outer_rh_lower` | Uszczelka osłony rozrządu (outer lower cover > RH lower) | LJQ101020 | **D** | Numer i odcinek (B, katalog); przekrój i przebieg – D. | rubber (D) | C |
| `seal_fcover_outer_lh_top` | Uszczelka osłony rozrządu (outer lower cover > LH top) | LJQ101010 | **D** | Numer i odcinek (B, katalog); przekrój i przebieg – D. | rubber (D) | C |
| `seal_fcover_outer_lh_2nd_top` | Uszczelka osłony rozrządu (outer lower cover > LH 2nd from top) | LJQ100430 | **D** | Numer i odcinek (B, katalog); przekrój i przebieg – D. | rubber (D) | C |
| `seal_fcover_outer_lh_2nd_bottom` | Uszczelka osłony rozrządu (outer lower cover > LH 2nd from bottom) | LJQ100450 | **D** | Numer i odcinek (B, katalog); przekrój i przebieg – D. | rubber (D) | C |
| `seal_fcover_outer_lh_bottom` | Uszczelka osłony rozrządu (outer lower cover > LH bottom) | LJQ101020 | **D** | Numer i odcinek (B, katalog); przekrój i przebieg – D. | rubber (D) | C |
| `seal_fcover_inner_upper_upper` | Uszczelka osłony rozrządu (inner upper cover > upper) | LJQ101080 | **D** | Numer i odcinek (B, katalog); przekrój i przebieg – D. | rubber (D) | C |
| `seal_fcover_inner_upper_lower` | Uszczelka osłony rozrządu (inner upper cover > lower) | LJQ101090 | **D** | Numer i odcinek (B, katalog); przekrój i przebieg – D. | rubber (D) | C |
| `seal_fcover_inner_lower_upper` | Uszczelka osłony rozrządu (inner lower cover > upper) | LJQ100630 | **D** | Numer i odcinek (B, katalog); przekrój i przebieg – D. | rubber (D) | C |
| `seal_fcover_inner_lower_lower` | Uszczelka osłony rozrządu (inner lower cover > lower) | LJQ100470 | **D** | Numer i odcinek (B, katalog); przekrój i przebieg – D. | rubber (D) | C |
| `screw_fs106201pl` | Śruba z łbem sześciokątnym z kołnierzem M6×20 (FS106201PL) | FS106201PL | **D** | Gwint i długość: dekoder numeru (C): Katalog Rimmer s.22: FS108256 = gwint M8, FS110306 = gwint M10; tytuły LR Direct: FS106106 M6×10, FS108206 M8×20, FS106127L M6×12, FS106206 M6×20, FS108126M M8×12, FS108161L M8×16, FS106125L M6×12, FS108257L M8×25; Rimmer Bros (odczyt 2026-12-22): FS110306 = M10 × 30, FS106257 = „M6 x 24” (reguła daje M6×25 – rozbieżność 1 mm). Łeb wg normy (DIN 6921 / ISO 4014/4017) – ZAŁOŻENIE (D). | steel_dark (D) | C |
| `screw_fs106205l` | Śruba z łbem sześciokątnym z kołnierzem M6×20 (FS106205L) | FS106205L | **D** | Gwint i długość: dekoder numeru (C): Katalog Rimmer s.22: FS108256 = gwint M8, FS110306 = gwint M10; tytuły LR Direct: FS106106 M6×10, FS108206 M8×20, FS106127L M6×12, FS106206 M6×20, FS108126M M8×12, FS108161L M8×16, FS106125L M6×12, FS108257L M8×25; Rimmer Bros (odczyt 2026-12-22): FS110306 = M10 × 30, FS106257 = „M6 x 24” (reguła daje M6×25 – rozbieżność 1 mm). Łeb wg normy (DIN 6921 / ISO 4014/4017) – ZAŁOŻENIE (D). | steel_dark (D) | C |
| `screw_fb106065l` | Śruba z łbem sześciokątnym z kołnierzem M6×30 (FB106065L) | FB106065L | **D** | Gwint i długość: dekoder numeru (C): Katalog Rimmer s.22: FB106081L = M6 × 40 mm, FB110091L = M10 × 45 mm (cyfry długości × 5); Rimmer Bros (odczyt 2026-12-22): FB110101 = M10 × 50, FB110186 = M10 × 90 – zgodne z regułą. Łeb wg normy (DIN 6921 / ISO 4014/4017) – ZAŁOŻENIE (D). | steel_dark (D) | C |
| `rear_cam_hub` | Piasta tylnego koła wałka | LHC100380 | **D** | Numer (B); wymiary – D. | steel (D) | C |
| `rear_cam_gear` | Koło wałka napędu pompy (30 z.) | LXX100010L | **D** | Numer (B); 30 zębów – D. | steel (D) | C |
| `screw_fs108181l` | Śruba z łbem sześciokątnym z kołnierzem M8×18 (FS108181L) | FS108181L | **D** | Gwint i długość: dekoder numeru (C): Katalog Rimmer s.22: FS108256 = gwint M8, FS110306 = gwint M10; tytuły LR Direct: FS106106 M6×10, FS108206 M8×20, FS106127L M6×12, FS106206 M6×20, FS108126M M8×12, FS108161L M8×16, FS106125L M6×12, FS108257L M8×25; Rimmer Bros (odczyt 2026-12-22): FS110306 = M10 × 30, FS106257 = „M6 x 24” (reguła daje M6×25 – rozbieżność 1 mm). Łeb wg normy (DIN 6921 / ISO 4014/4017) – ZAŁOŻENIE (D). | steel_dark (D) | C |
| `pump_gear` | Koło pompy wtryskowej (30 z.) | MVE100100 | **D** | Numer (B); 30 zębów (n = ½ wału) – D. | steel (D) | C |
| `pump_shaft_nut` | Nakrętka wałka pompy M12×1,5 z podkładką sprężystą | ERR5634E | **D** | W zespole pompy ERR5634E (B); wymiary – D. | steel_dark (D) | C |
| `timing_belt_rear` | Pasek rozrządu tylny (napęd pompy) | MVF100040 | **D** | Numer (B); 82 zęby i zarys – D; długość = zęby × podziałka. | rubber (D) | C |
| `rear_tensioner_base` | Napinacz tylny – mimośród z płytką | LHP100550L | **D** | Numer (B); mimośród 6 mm – D. | steel (D) | C |
| `rear_tensioner_roller` | Rolka napinacza tylnego | LHP100550L | **D** | Część LHP100550L; wymiary – D. | steel (D) | C |
| `screw_ss110201e` | Śruba z łbem sześciokątnym z kołnierzem M10.0×20.0 (SS110201E) | SS110201E | **D** | Gwint i długość: dekoder numeru (D): analogia do rodziny FS – niepotwierdzona. Łeb wg normy (DIN 6921 / ISO 4014/4017) – ZAŁOŻENIE (D). Rodzina SS (wkręt) – przyjęto łeb z kołnierzem (D). | steel_dark (D) | C |
| `rear_cover_inner` | Osłona tylna wewnętrzna | LJJ100380L | **D** | Numer (B); kształt – D. | plastic (D) | C |
| `rear_cover_outer` | Osłona tylna zewnętrzna | LJR103770 | **D** | Numer (B); kształt – D. | plastic (D) | C |
| `rear_cover_seal` | Uszczelka tylnej osłony rozrządu | LJQ100690 | **D** | Numer (B); przekrój – D. | rubber (D) | C |
| `screw_fs106127ml` | Śruba z łbem sześciokątnym z kołnierzem M6×12 (FS106127ML) | FS106127ML | **D** | Gwint i długość: dekoder numeru (C): Katalog Rimmer s.22: FS108256 = gwint M8, FS110306 = gwint M10; tytuły LR Direct: FS106106 M6×10, FS108206 M8×20, FS106127L M6×12, FS106206 M6×20, FS108126M M8×12, FS108161L M8×16, FS106125L M6×12, FS108257L M8×25; Rimmer Bros (odczyt 2026-12-22): FS110306 = M10 × 30, FS106257 = „M6 x 24” (reguła daje M6×25 – rozbieżność 1 mm). Łeb wg normy (DIN 6921 / ISO 4014/4017) – ZAŁOŻENIE (D). | steel_dark (D) | C |
| `injection_pump` | Pompa wtryskowa rozdzielaczowa (Bosch VP37) | ERR5634E | **D** | Numer (B); typ VP37 (C); kształt korpusu, kołnierz i króćce – D. | aluminium (D) | C |
| `pump_drive_shaft` | Wałek napędowy pompy wtryskowej (stożek, wpust, gwint M12×1,5) | ERR5634E | **D** | W zespole pompy ERR5634E (B); wymiary – D. | steel (D) | C |
| `pump_shutoff_solenoid` | Elektrozawór odcięcia paliwa | MAM100020L | **D** | Numer (B); gwint M19×1,5 – D. | steel (D) | C |
| `screw_injpump_m8x30` | Śruba z kołnierzem M8×30 mocowania pompy (numer nieustalony) | — | **D** | Gwint i długość: wymiary przyjęte z otworu w modelu (numer spoza dekodowanych rodzin). Łeb wg normy (DIN 6921 / ISO 4014/4017) – ZAŁOŻENIE (D). Brak pozycji w katalogu projektu (D). | steel_dark (D) | C |
| `injector` | Wtryskiwacz (bez przewodu) | MSC100620 | **D** | Numer i ilość 3 (B); zasilanie osiowo od góry, boczny przelew, wybranie pod docisk – rysunek JLR LB0141 (C); wymiary D. | steel (D) | C |
| `injector_flylead` | Wtryskiwacz nr 1 z czujnikiem ruchu iglicy (interpretacja) | MSC100610 | **D** | Numer i ilość 1 (B); przewód = czujnik ruchu iglicy – interpretacja niepotwierdzona; kształt D. | steel (D) | C |
| `injector_lead` | Przewód z wtyczką czujnika wtryskiwacza 1 (część zespołu MSC100610) | MSC100610 | **D** | Część zespołu MSC100610 („z przewodem” – B); kształt wtyczki, liczba styków i trasa – D. | plastic (D) | C |
| `injector_washer` | Podkładka uszczelniająca wtryskiwacza | ERR4621 | **D** | Numer (B); ⌀17,1/⌀7,6 – D. | copper (D) | C |
| `leakoff_banjo_1` | Końcówka przelewu wtryskiwacza 1 (1 króćec) | MSP100730L | **D** | Z zestawu MSP100730L (B); układ króćców wg rysunku LB0141 (C); wymiary – D. | steel (D) | C |
| `leakoff_banjo_2` | Końcówka przelewu wtryskiwacza 2 (2 króćce) | MSP100730L | **D** | Z zestawu MSP100730L (B); układ króćców wg rysunku LB0141 (C); wymiary – D. | steel (D) | C |
| `leakoff_banjo_3` | Końcówka przelewu wtryskiwacza 3 (3 króćce) | MSP100730L | **D** | Z zestawu MSP100730L (B); układ króćców wg rysunku LB0141 (C); wymiary – D. | steel (D) | C |
| `leakoff_banjo_4` | Końcówka przelewu wtryskiwacza 4 (1 króćec) | MSP100730L | **D** | Z zestawu MSP100730L (B); układ króćców wg rysunku LB0141 (C); wymiary – D. | steel (D) | C |
| `leakoff_washer` | Podkładka uszczelniająca przelewu | ERR1304 | **D** | Numer i ilość 8 (B); ⌀8,2/⌀13×1,5 – D. | copper (D) | C |
| `leakoff_bolt` | Śruba drążona przelewu M8×1 | MSP100730L | **D** | Z zestawu MSP100730L (B); M8×1×18 – D. | steel (D) | C |
| `injector_clamp` | Docisk wtryskiwacza (widełki) | MUX100060L | **D** | Numer (B); widły w wybraniu wtryskiwacza, śruba od przodu – rysunek LB0141 (C); wymiary – D. | steel (D) | C |
| `injector_clamp_screw` | Śruba docisku wtryskiwacza M8×25 | FT108255L | **D** | Numer (B); dekoder FT: M8×25 (D). | steel_dark (D) | C |
| `hp_union_nut` | Nakrętka przewodu wtryskowego M12×1,5 | — | **D** | M12×1,5, sz. 17 – D. | steel (D) | C |
| `hp_pipe_1` | Przewód wtryskowy cylindra 1 | — | **D** | ⌀6×2 (D); trasa D: od głowicy rozdzielacza pompy w górę przed głowicą silnika i łukiem do wtryskiwacza od góry; wszystkie 4 przewody mają tę samą długość osi 471 mm (założenie konstrukcyjne). | steel (D) | C |
| `hp_pipe_2` | Przewód wtryskowy cylindra 2 | — | **D** | ⌀6×2 (D); trasa D: od głowicy rozdzielacza pompy w górę przed głowicą silnika i łukiem do wtryskiwacza od góry; wszystkie 4 przewody mają tę samą długość osi 471 mm (założenie konstrukcyjne). | steel (D) | C |
| `hp_pipe_3` | Przewód wtryskowy cylindra 3 | — | **D** | ⌀6×2 (D); trasa D: od głowicy rozdzielacza pompy w górę przed głowicą silnika i łukiem do wtryskiwacza od góry; wszystkie 4 przewody mają tę samą długość osi 471 mm (założenie konstrukcyjne). | steel (D) | C |
| `hp_pipe_4` | Przewód wtryskowy cylindra 4 | — | **D** | ⌀6×2 (D); trasa D: od głowicy rozdzielacza pompy w górę przed głowicą silnika i łukiem do wtryskiwacza od góry; wszystkie 4 przewody mają tę samą długość osi 471 mm (założenie konstrukcyjne). | steel (D) | C |
| `hp_clip` | Obejma przewodów wtryskowych | — | **D** | Kształt – D. | plastic (D) | C |
| `leakoff_pipe_1` | Rurka przelewu 1–2 | MSP100850L | **D** | Numer i ilość 3 (B); przebieg od górnego króćca do bocznego następnej końcówki – rysunek LB0141 (C); ⌀4×⌀2,4 – D. | plastic (D) | C |
| `leakoff_pipe_2` | Rurka przelewu 2–3 | MSP100850L | **D** | Numer i ilość 3 (B); przebieg od górnego króćca do bocznego następnej końcówki – rysunek LB0141 (C); ⌀4×⌀2,4 – D. | plastic (D) | C |
| `leakoff_pipe_3` | Rurka przelewu 3–4 | MSP100850L | **D** | Numer i ilość 3 (B); przebieg od górnego króćca do bocznego następnej końcówki – rysunek LB0141 (C); ⌀4×⌀2,4 – D. | plastic (D) | C |
| `leakoff_return_pipe` | Rurka przelewu do szyny paliwowej | MSP100840L | **D** | Numer (B); trasa D; szyna paliwowa PEP103060 niezamodelowana – dolny koniec rurki jest swobodny. | plastic (D) | C |
| `glow_plug` | Świeca żarowa M10×1 | NCC100050L | **D** | Numer (B); M10×1, dł. 105 (zamiennik Kamoka KP024 – D); 4 świece (katalog: 3 lub 4 zależnie od nr silnika). | steel (D) | C |
| `glow_nut` | Nakrętka zacisku świecy M4 | NH104041L | **D** | Numer (B); dekoder NH: M4 (D). | steel_dark (D) | C |
| `glow_harness` | Wiązka świec żarowych | NCD100080L | **D** | Numer (B); przebieg – D. | copper (D) | C |
| `oil_pump_housing` | Obudowa pompy oleju (pokrywa przednia bloku) | LPF101200 | **D** | Numer (B); kształt i wymiary – D. | aluminium (D) | C |
| `oil_pump_gasket` | Uszczelka pompy oleju | LVG10005 | **D** | Numer (B); kształt i wymiary – D. | composite (D) | C |
| `front_crank_seal` | Uszczelniacz przedni wału | WZX1915 | **D** | Numer (B); kształt i wymiary – D. | rubber (D) | C |
| `relief_plunger` | Tłoczek zaworu redukcyjnego | WZX1917 | **D** | Numer (B); kształt i wymiary – D. | steel (D) | C |
| `relief_spring` | Sprężyna zaworu redukcyjnego | WZX1917 | **D** | Numer (B); kształt i wymiary – D. | steel (D) | C |
| `relief_plug` | Korek zaworu redukcyjnego | WZX1917 | **D** | Numer (B); kształt i wymiary – D. | steel_dark (D) | C |
| `oil_thermostat` | Termostat oleju (obejście chłodnicy) | LQX100110L | **D** | Numer (B); kształt i wymiary – D. | steel (D) | C |
| `thermostat_plug` | Korek termostatu oleju | LQX100120L | **D** | Numer (B); kształt i wymiary – D. | steel_dark (D) | C |
| `thermostat_plug_washer` | Podkładka korka termostatu | LRH100000L | **D** | Numer (B); kształt i wymiary – D. | copper (D) | C |
| `filter_adaptor` | Króciec filtra oleju (drążony) | CAM5331L | **D** | Numer (B); kształt i wymiary – D. | steel (D) | C |
| `oil_pressure_switch` | Włącznik ciśnienia oleju | NUC10003 | **D** | Numer (B); kształt i wymiary – D. | steel (D) | C |
| `oil_filter` | Filtr oleju puszkowy | ERR5542 | **D** | Numer (B); kształt i wymiary – D. | steel (D) | C |
| `oil_pump_inner_rotor` | Wirnik wewnętrzny pompy (8 zębów) | LPF101200 | **D** | Część LPF101200; zarys sprzężony 8/9 (e = 3) – D. | steel (D) | C |
| `oil_pump_outer_rotor` | Wirnik zewnętrzny pompy (9 zębów) | LPF101200 | **D** | Część LPF101200; zarys – D; prędkość 8/9 wału. | steel (D) | C |
| `screw_lyg10035l` | Śruba z łbem sześciokątnym z kołnierzem M6.0×30.0 (LYG10035L) | LYG10035L | **D** | Gwint i długość: wymiary przyjęte z otworu w modelu (numer spoza dekodowanych rodzin). Łeb wg normy (DIN 6921 / ISO 4014/4017) – ZAŁOŻENIE (D). Wymiary z opisu katalogu: M6 × 30 mm (C). | steel_dark (D) | C |
| `screw_fb106081l` | Śruba z łbem sześciokątnym z kołnierzem M6×40 (FB106081L) | FB106081L | **D** | Gwint i długość: dekoder numeru (C): Katalog Rimmer s.22: FB106081L = M6 × 40 mm, FB110091L = M10 × 45 mm (cyfry długości × 5); Rimmer Bros (odczyt 2026-12-22): FB110101 = M10 × 50, FB110186 = M10 × 90 – zgodne z regułą. Łeb wg normy (DIN 6921 / ISO 4014/4017) – ZAŁOŻENIE (D). | steel_dark (D) | C |
| `screw_fb110091l` | Śruba z łbem sześciokątnym z kołnierzem M10×45 (FB110091L) | FB110091L | **D** | Gwint i długość: dekoder numeru (C): Katalog Rimmer s.22: FB106081L = M6 × 40 mm, FB110091L = M10 × 45 mm (cyfry długości × 5); Rimmer Bros (odczyt 2026-12-22): FB110101 = M10 × 50, FB110186 = M10 × 90 – zgodne z regułą. Łeb wg normy (DIN 6921 / ISO 4014/4017) – ZAŁOŻENIE (D). | steel_dark (D) | C |
| `oil_sump` | Miska olejowa | LSB102490 | **D** | Numer (B); kołnierz 6 mm, 17 otworów (B: liczba śrub), kształt – D. | steel (D) | C |
| `sump_drain_plug` | Korek spustowy miski | LSF100040L | **D** | Numer (B); gwint – D. | steel_dark (D) | C |
| `sump_plug_washer` | Podkładka korka spustowego (aluminium) | ALU1403L | **D** | Numer (B); wymiary – D. | aluminium (D) | C |
| `oil_temp_sensor` | Czujnik temperatury oleju | ERR6397 | **D** | Numer (B); położenie w misce i gwint – ZAŁOŻENIE (D, nie potwierdzono w źródłach). | steel (D) | C |
| `screw_fs108256` | Śruba z łbem sześciokątnym z kołnierzem M8×25 (FS108256) | FS108256 | **D** | Gwint i długość: dekoder numeru (C): Katalog Rimmer s.22: FS108256 = gwint M8, FS110306 = gwint M10; tytuły LR Direct: FS106106 M6×10, FS108206 M8×20, FS106127L M6×12, FS106206 M6×20, FS108126M M8×12, FS108161L M8×16, FS106125L M6×12, FS108257L M8×25; Rimmer Bros (odczyt 2026-12-22): FS110306 = M10 × 30, FS106257 = „M6 x 24” (reguła daje M6×25 – rozbieżność 1 mm). Łeb wg normy (DIN 6921 / ISO 4014/4017) – ZAŁOŻENIE (D). | steel_dark (D) | C |
| `pickup_pipe` | Smok – rura ssawna z sitem | ERR6229 | **D** | Numer (B); kształt i trasa – D. | steel (D) | C |
| `pickup_oring` | Pierścień uszczelniający rury smoka | CDU1344L | **D** | Numer (B); kształt i trasa – D. | rubber (D) | C |
| `pickup_bracket` | Wspornik rury smoka | ERR6229 | **D** | Numer (B); kształt i trasa – D. | steel (D) | C |
| `dipstick_tube` | Rurka bagnetu ze wspornikiem | ERR5646L | **D** | Numer (B); kształt i trasa – D. | steel (D) | C |
| `dipstick` | Bagnet poziomu oleju | ERR6219 | **D** | Numer (B); kształt i trasa – D. | steel (D) | C |
| `dipstick_handle` | Uchwyt bagnetu (żółty, część zespołu ERR6219) | ERR6219 | **D** | Numer (B); kształt i trasa – D. | plastic_yellow (D) | C |
| `screw_fs106181ml` | Śruba z łbem sześciokątnym z kołnierzem M6×18 (FS106181ML) | FS106181ML | **D** | Gwint i długość: dekoder numeru (C): Katalog Rimmer s.22: FS108256 = gwint M8, FS110306 = gwint M10; tytuły LR Direct: FS106106 M6×10, FS108206 M8×20, FS106127L M6×12, FS106206 M6×20, FS108126M M8×12, FS108161L M8×16, FS106125L M6×12, FS108257L M8×25; Rimmer Bros (odczyt 2026-12-22): FS110306 = M10 × 30, FS106257 = „M6 x 24” (reguła daje M6×25 – rozbieżność 1 mm). Łeb wg normy (DIN 6921 / ISO 4014/4017) – ZAŁOŻENIE (D). | steel_dark (D) | C |
| `screw_fs108122` | Śruba z łbem sześciokątnym z kołnierzem M8×12 (FS108122) | FS108122 | **D** | Gwint i długość: dekoder numeru (C): Katalog Rimmer s.22: FS108256 = gwint M8, FS110306 = gwint M10; tytuły LR Direct: FS106106 M6×10, FS108206 M8×20, FS106127L M6×12, FS106206 M6×20, FS108126M M8×12, FS108161L M8×16, FS106125L M6×12, FS108257L M8×25; Rimmer Bros (odczyt 2026-12-22): FS110306 = M10 × 30, FS106257 = „M6 x 24” (reguła daje M6×25 – rozbieżność 1 mm). Łeb wg normy (DIN 6921 / ISO 4014/4017) – ZAŁOŻENIE (D). | steel_dark (D) | C |
| `oil_cooler` | Chłodnica oleju (płaszczowo-rurowa) | PBC101260 | **D** | Numer (B); budowa i wymiary – D (obieg cieczy – założenie do weryfikacji). | aluminium (D) | C |
| `cooler_cap_rh` | Pokrywa chłodnicy oleju prawa z rurą wewnętrzną | PBQ100000 | **D** | Numer (B); budowa i wymiary – D (obieg cieczy – założenie do weryfikacji). | aluminium (D) | C |
| `cooler_cap_lh` | Pokrywa chłodnicy oleju lewa = obudowa termostatu | PBQ100010 | **D** | Numer (B); budowa i wymiary – D (obieg cieczy – założenie do weryfikacji). | aluminium (D) | C |
| `engine_thermostat` | Termostat układu chłodzenia | PBM100040 | **D** | Numer (B); budowa i wymiary – D (obieg cieczy – założenie do weryfikacji). | steel (D) | C |
| `oring_lue100110` | Pierścień uszczelniający pokrywy chłodnicy (zaciśnięty) | LUE100110 | **D** | Numer i ilość 2 (B); przekrój po zaciśnięciu – D. | rubber (D) | C |
| `screw_4378449` | Śruba z łbem sześciokątnym z kołnierzem M6×25 (4378449) | 4378449 | **D** | Gwint i długość: dekoder numeru (C): Rimmer Bros, pozycja 4378449: „Setscrew Flanged Head M6 x 25” (rimmerbros.com/Item--i-4378449, odczyt 2026-12-22). Łeb wg normy (DIN 6921 / ISO 4014/4017) – ZAŁOŻENIE (D). | steel_dark (D) | C |
| `screw_fs110251l` | Śruba z łbem sześciokątnym z kołnierzem M10×25 (FS110251L) | FS110251L | **D** | Gwint i długość: dekoder numeru (C): Katalog Rimmer s.22: FS108256 = gwint M8, FS110306 = gwint M10; tytuły LR Direct: FS106106 M6×10, FS108206 M8×20, FS106127L M6×12, FS106206 M6×20, FS108126M M8×12, FS108161L M8×16, FS106125L M6×12, FS108257L M8×25; Rimmer Bros (odczyt 2026-12-22): FS110306 = M10 × 30, FS106257 = „M6 x 24” (reguła daje M6×25 – rozbieżność 1 mm). Łeb wg normy (DIN 6921 / ISO 4014/4017) – ZAŁOŻENIE (D). | steel_dark (D) | C |
| `cooler_pipe_a` | Rura olejowa chłodnicy (silnik → chłodnica) | ERR7141L | **D** | Numer (B); ⌀10×1, trasa – D. | steel (D) | C |
| `cooler_pipe_b` | Rura olejowa chłodnicy (chłodnica → silnik) | ERR7140L | **D** | Numer (B); ⌀10×1, trasa – D. | steel (D) | C |
| `oring_esr1594l` | Pierścień uszczelniający końcówki rury olejowej | ESR1594L | **D** | Numer i ilość 4 (B); przekrój – D. | rubber (D) | C |
| `cooling_jet` | Dysza chłodzenia tłoka | ERR5197 | **D** | Numer i ilość 4 (B); położenie poza obwiednią ruchu korbowodu, kąt 25° – D. | steel (D) | C |
| `screw_lfh100170l` | Śruba drążona dyszy chłodzenia M8 | LFH100170L | **D** | Numer i ilość 4 (B); M8×18 – D. | steel_dark (D) | C |
| `outlet_elbow` | Króciec wylotu cieczy (kolano) z głowicy | PEQ100710L | **D** | Numer i skład zespołu (B: katalog – kolano z uszczelką i śrubami); położenie na przedniej ścianie głowicy przy końcu od rozrządu i króciec skierowany ku skrzyni biegów – rysunki JLR LB0011, LB0038A i LL0066 (C); kształt wg zdjęcia sprzedawcy (C), wymiary D; gwinty nadlewów M10×1 – ZAŁOŻENIE. | aluminium (D) | C |
| `outlet_seal` | Uszczelka króćca wylotu cieczy | PES100130L | **D** | Numer (B); profil 2,4 × 1,6 w rowku kołnierza (po zaciśnięciu) – D. | rubber (D) | C |
| `screw_fs108207l` | Śruba z łbem sześciokątnym z kołnierzem M8×20 (FS108207L) | FS108207L | **D** | Gwint i długość: dekoder numeru (C): Katalog Rimmer s.22: FS108256 = gwint M8, FS110306 = gwint M10; tytuły LR Direct: FS106106 M6×10, FS108206 M8×20, FS106127L M6×12, FS106206 M6×20, FS108126M M8×12, FS108161L M8×16, FS106125L M6×12, FS108257L M8×25; Rimmer Bros (odczyt 2026-12-22): FS110306 = M10 × 30, FS106257 = „M6 x 24” (reguła daje M6×25 – rozbieżność 1 mm). Łeb wg normy (DIN 6921 / ISO 4014/4017) – ZAŁOŻENIE (D). | steel_dark (D) | C |
| `wp_housing` | Obudowa ze wspornikiem pompy cieczy (wersja z klimatyzacją) | ERR6249 | **D** | Numer, wariant z klimatyzacją i 2 kołki ERR3286 w zestawie (B: katalog). Kształt korpusu, komory, przylgi pompy wspomagania (5 gwintów M8 – interpretacja fragmentu wpisu na forum „5 bolts”, C/D) i płyty z 3 otworami M8 – D; część wspornikowa pod osprzęt – kształt nieznany, niezamodelowana. Położenie na bloku (przód, strona −Y – przeciwna kolektorom, oś równoległa do wału) – ZAŁOŻENIE (D) z wolnej przestrzeni w modelu i fragmentów wpisów na forum widocznych w wynikach wyszukiwania (strony niedostępne): „water pump hidden behind the power steering pump” – C. | aluminium (D) | C |
| `dowel_err3286` | Kołek ustalający ⌀8.0×14.0 (ERR3286) | ERR3286 | **D** | Średnica dobrana do otworu w modelu, długość z głębokości gniazd – D. | steel (D) | C |
| `wp_dring_port` | Pierścień D przelotu obudowa pompy – blok (komplet PFQ10001L, 3/3) | PFQ10001L | **D** | Numer kompletu (B); liczba pierścieni w komplecie (3) i miejsca – interpretacja (D); przekrój po zaciśnięciu – D. | rubber (D) | C |
| `screw_wpump_m8x20` | Śruba z łbem sześciokątnym z kołnierzem M8×20 | — | **D** | Gwint i długość: wymiary przyjęte z otworu w modelu (numer spoza dekodowanych rodzin). Łeb wg normy (DIN 6921 / ISO 4014/4017) – ZAŁOŻENIE (D). | steel_dark (D) | C |
| `wp_pump` | Pompa cieczy (wkład z wirnikiem) | PEB102420L | **D** | Numer (B). Kształt wg zdjęcia w katalogu (C): korpus misowy, kołnierz wielokątny z uszami, wirnik otwarty z 7 łopatkami; ⌀ wirnika 66 mm – C (opisy zamienników w wynikach wyszukiwania, strony sklepu nieodczytane; inne opisy podają 85,5 mm – rozbieżność nierozstrzygnięta); pozostałe wymiary, okna przepływu i nosek ze sprzęgłem – D. Położenie na bloku (przód, strona −Y – przeciwna kolektorom, oś równoległa do wału) – ZAŁOŻENIE (D) z wolnej przestrzeni w modelu i fragmentów wpisów na forum widocznych w wynikach wyszukiwania (strony niedostępne): „water pump hidden behind the power steering pump” – C. | aluminium (D) | C |
| `wp_nose_oring` | Pierścień O noska pompy cieczy (zaciśnięty) | ERR6711 | **D** | Numer i opis „'O' ring, water pump nose” (B); wymiary po zaciśnięciu – D. | rubber (D) | C |
| `wp_dring_housing` | Pierścień D obudowa – kołnierz pompy (komplet PFQ10001L, 1/3) | PFQ10001L | **D** | Numer kompletu (B); miejsce (rowek czołowy obudowy) – interpretacja (D); przekrój po zaciśnięciu – D. | rubber (D) | C |
| `wp_cover` | Pokrywa tylna pompy cieczy z króćcem wlotu | PEN100440L | **D** | Numer i 5 śrub 4378449 (B). Kształt wg zdjęcia w katalogu (C): kołnierz z 5 uszami, kopułka z 4 żebrami, osiowy króciec; wymiary – D; boczny nadlew ze zdjęcia (funkcja nieznana) – niezamodelowany. Położenie na bloku (przód, strona −Y – przeciwna kolektorom, oś równoległa do wału) – ZAŁOŻENIE (D) z wolnej przestrzeni w modelu i fragmentów wpisów na forum widocznych w wynikach wyszukiwania (strony niedostępne): „water pump hidden behind the power steering pump” – C. | aluminium (D) | C |
| `wp_dring_cover` | Pierścień D pokrywa – kołnierz pompy (komplet PFQ10001L, 2/3) | PFQ10001L | **D** | Numer kompletu (B); miejsce (rowek czołowy pokrywy) – interpretacja (D); przekrój po zaciśnięciu – D. | rubber (D) | C |
| `manifold_gasket` | Uszczelka kolektorów (wspólna: dolot i wydech) | LKJ100790 | **D** | Numer (B); 8 okien w rzędzie W-D-D-W-W-D-D-W i 12 otworów – zdjęcie sprzedawcy i rysunek JLR LB0108 (C); wymiary – D. | composite (D) | C |
| `inlet_manifold` | Kolektor dolotowy z komorą | LKB106700L | **D** | Numer (B); kształt wg zdjęcia sprzedawcy: komora z 8 żebrami, dwie grupy kanałów, czerpnia pośrodku, 2 słupki osłony silnika, korek na końcu (C); wymiary odczytane ze zdjęcia ±15 mm – D. | aluminium (D) | C |
| `screw_ft108301ml` | Śruba z łbem sześciokątnym z kołnierzem M8×30 (FT108301ML) | FT108301ML | **D** | Gwint i długość: dekoder numeru (D): analogia do rodziny FS – niepotwierdzona. Łeb wg normy (DIN 6921 / ISO 4014/4017) – ZAŁOŻENIE (D). | steel_dark (D) | C |
| `stud_te108101l` | Szpilka M8×50 kolektora (TE108101L) | TE108101L | **D** | Numer i ilość (B: 2 dla dolotu, 4 dla wydechu); M8×50 z dekodera numeru (założenie „długość × 5”) – D. | steel (D) | C |
| `nut_fn108046` | Nakrętka M8 z kołnierzem (FN108046) | FN108046 | **D** | Numer i ilość (B); M8 z dekodera, kształt wg DIN 6923 – D. | steel_dark (D) | C |
| `duct_gasket` | Uszczelka kanału dolotowego i EGR | WAL100120 | **D** | Numer – sprzedawcy (C); proporcje ze zdjęcia (C), skala z założonej średnicy otworów śrub 9,0 mm – D. | composite (D) | C |
| `intake_duct` | Kanał dolotowy (nad pokrywą wałka) | LKB106420L | **D** | Numer – sprzedawcy i karta JLR (C); kształt wg zdjęcia sprzedawcy: prostokątny kołnierz, odnoga spalin EGR, okrągły króciec, ucho wkrętu osłony (C); położenie pod środkowym pasem osłony – zdjęcie właściciela (C); wymiary – D. | aluminium (D) | C |
| `screw_fs108305l` | Śruba z łbem sześciokątnym z kołnierzem M8×30 (FS108305L) | FS108305L | **D** | Gwint i długość: dekoder numeru (C): Katalog Rimmer s.22: FS108256 = gwint M8, FS110306 = gwint M10; tytuły LR Direct: FS106106 M6×10, FS108206 M8×20, FS106127L M6×12, FS106206 M6×20, FS108126M M8×12, FS108161L M8×16, FS106125L M6×12, FS108257L M8×25; Rimmer Bros (odczyt 2026-12-22): FS110306 = M10 × 30, FS106257 = „M6 x 24” (reguła daje M6×25 – rozbieżność 1 mm). Łeb wg normy (DIN 6921 / ISO 4014/4017) – ZAŁOŻENIE (D). Numer: karta katalogu JLR Classic (C). | steel_dark (D) | C |
| `intake_hose` | Przewód dolotowy (od chłodnicy powietrza) | PNH101720 | **D** | Numer (B; dla nadwozi od XA640926, wcześniej PNH101470); przebieg z przodu silnika ku skrzyni biegów – zdjęcie właściciela (C), wymiary D. Na zdjęciu przewód jest dzielony i ma dodatkowe opaski – katalog podaje jeden przewód; oryginalność niepotwierdzona. | rubber (D) | C |
| `intake_hose_clip` | Opaska ślimakowa przewodu dolotowego | — | **D** | Kształt i wymiary – D. | steel (D) | C |
| `breather_hose` | Przewód odpowietrzenia pokrywy wałka | ERR6161 | **D** | Numer (B); początek na króćcu pokrywy wałka (LB0008a – C); dalszy przebieg D. | rubber (D) | C |
| `breather_clip` | Opaska przewodu odpowietrzenia | PYC101400 | **D** | Numer i ilość 2 (B); kształt – D. | steel (D) | C |
| `depression_valve` | Zawór regulacji podciśnienia w skrzyni korbowej | LLN100140L | **D** | Numer (B); okrągła puszka z bocznym i dolnym króćcem – zdjęcie sprzedawcy (C); położenie wg zdjęcia właściciela ±30 mm; wymiary – D. | plastic (D) | C |
| `exhaust_manifold` | Kolektor wydechowy | ERR6154 | **D** | Numer (B); układ odczytany z rysunku JLR EABYHC1A przez nałożenie rzutu modelu na rysunek: 3 kołnierze (1/2/1), rura zbiorcza z tyłu, kołnierz turbosprężarki przy skrzyni biegów z przylgą do góry, króciec EGR, 2 listwy z otworami i 2 półki o nieustalonym przeznaczeniu (C); wymiary ±3 mm w płaszczyźnie kołnierzy, ±10 mm w głębokości, grubość ścianek założona – D. | cast_iron_exhaust (D) | C |
| `manifold_spacer` | Tulejka pod nakrętkę szpilki kolektorów | LKS100150L | **D** | Numer i ilość 4 (B); opis katalogu JLR „Spacer-exhaust manifold stud nut” (C); ⌀18 × 10 mm dobrane do długości szpilki M8×50 – D. | steel (D) | C |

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
| C | 2 |
| D | 190 |
| E | 149 |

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

Wszystkie pozycje BOM pojazdu poza silnikiem mają status QA **E** (brak geometrii); pozycje powiązane z modelem CAD silnika (liczba: 192) mają status **D**.
