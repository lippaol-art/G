# Specyfikacja techniczna – Freelander I MY1999 2.0 L-Series

> Plik generowany: `python DATABASE/tools/gen_docs.py` z `DATABASE/data/specs.json` i `ENGINE/cad/params_l_series.json`. Nie edytuj ręcznie.

Pojazd: Land Rover Freelander I (L314), MY1999, 5-drzwiowy, LHD, 2.0 L-Series diesel (20T2N), manual PG1, rynek europejski

## Skala wiarygodności

| Status | Znaczenie |
|---|---|
| **A** | Potwierdzone oficjalną dokumentacją producenta (Land Rover) – brak takich wpisów, dopóki nie zdobędziemy legalnej dokumentacji fabrycznej |
| **B** | Zgodne w >=2 niezależnych źródłach LUB potwierdzone obliczeniem krzyżowym LUB katalogiem części z numerami LR |
| **C** | Źródła wtórne (serwisy ze specyfikacjami, fora, wiki) – bez potwierdzenia krzyżowego |
| **D** | Wartość przybliżona / wywnioskowana – oznaczona jako założenie |
| **E** | Brak danych |

## Dane pojazdu i podzespołów

| ID | Parametr | Wartość | Jedn. | Status | Źródła | Uwagi / obliczenia / wartości alternatywne |
|---|---|---|---|---|---|---|
| `veh.body` | Nadwozie | 5-drzwiowe kombi (Station Wagon) | — | **B** | SRC-RIMMER-CAT-2017:p7, SRC-CARSALES-1999DI | Kod VIN znak 7 = 'B' (5 door station wagon) wg katalogu Rimmer str. 7. |
| `veh.vin_pattern` | Oczekiwany wzorzec VIN egzemplarza | SALLN?BB8XA?????? | — | **B** | SRC-RIMMER-CAT-2017:p7 | S=Europa, A=UK, L=Land Rover UK, L=marka, N=Freelander, ?=poziom wyposażenia, B=5 drzwi, B=2.0 L Series (TCIE) diesel, 8=LHD manual, X=MY1999, A=Solihull, ostatnie 6 = numer seryjny. Rzeczywisty VIN potrzebny do rozstrzygnięcia punktów zmian w MY1999. |
| `veh.length` | Długość całkowita | 4382 | mm | **C** | SRC-CARSALES-1999DI, SRC-ULTIMATESPECS-7377, SRC-AUTODATA-5181 | Źródła wtórne zgodne co do ±2 mm. Wikipedia podaje 4445 mm dla 5-drzwiowego 2001-2003 – inny rocznik. · alternatywy: 4380 (SRC-AUTODATA-5181) |
| `veh.width` | Szerokość (bez lusterek) | 1805 | mm | **C** | SRC-CARSALES-1999DI, SRC-ULTIMATESPECS-7377, SRC-AUTODATA-5181 |  |
| `veh.height` | Wysokość | 1757 | mm | **C** | SRC-CARSALES-1999DI, SRC-ULTIMATESPECS-7377 | alternatywy: 1760 (SRC-AUTODATA-5181) |
| `veh.wheelbase` | Rozstaw osi | 2555 | mm | **C** | SRC-CARSALES-1999DI, SRC-ULTIMATESPECS-7377 | Rozbieżność 2555-2565 mm między źródłami. Do potwierdzenia pomiarem egzemplarza lub dokumentacją fabryczną. · alternatywy: 2560 (SRC-AUTODATA-5181); 2565 (SRC-WIKI-FREELANDER (dla 2001+)) |
| `veh.track_front` | Rozstaw kół przednich | 1534 | mm | **C** | SRC-CARSALES-1999DI | alternatywy: 1535 (SRC-AUTODATA-5181) |
| `veh.track_rear` | Rozstaw kół tylnych | 1545 | mm | **C** | SRC-CARSALES-1999DI, SRC-AUTODATA-5181 |  |
| `veh.kerb_mass` | Masa własna | 1565 | kg | **C** | SRC-CARSALES-1999DI | Specyfikacja australijska; wersja europejska może się różnić. · alternatywy: 1545 (SRC-ULTIMATESPECS-7377); 1405 (SRC-AUTODATA-5181 (wartość odstająca)) |
| `veh.gvm` | Dopuszczalna masa całkowita | 2050 | kg | **C** | SRC-CARSALES-1999DI, SRC-AUTODATA-5181 | Właściwą wartość podaje tabliczka znamionowa na lewym słupku B (pozycja 3 wg katalogu Rimmer str. 7). |
| `veh.fuel_tank` | Pojemność zbiornika paliwa | 59 | l | **C** | SRC-AUTODATA-5181 |  |
| `veh.ident.front_indicators` | Kierunkowskazy przednie MY1999 | pomarańczowe (amber) | — | **B** | SRC-RIMMER-CAT-2017:p7 | Katalog: od MY2001 przezroczyste; 'up until 1999 they'd been amber'. |
| `veh.ident.bumpers` | Kolor zderzaków/nakładek nadkoli MY1999 | Hatton Grey | — | **B** | SRC-RIMMER-CAT-2017:p7 | Katalog: MY2002 zmiana na czarne w miejsce 'Hatton Grey used in previous years'. |
| `wheel.tyre_size` | Rozmiar opon (fabrycznie, felga stalowa) | 195/80 R15 | — | **C** | SRC-CARSALES-1999DI, SRC-ULTIMATESPECS-7377, SRC-AUTODATA-5181 | Egzemplarz ma 'oryginalne felgi' – rozmiar NIEPOTWIERDZONY (możliwe też 215/65 R16 na alufelgach wg tirewheelguide). Pytanie do właściciela. |
| `wheel.rim` | Felga (wariant stalowy) | 15x5.5 ET46 | — | **C** | SRC-CARSALES-1999DI, SRC-TIREWHEELGUIDE-1999 |  |
| `wheel.pcd` | Rozstaw śrub | 5x114.3 | mm | **C** | SRC-TIREWHEELGUIDE-1999 |  |
| `wheel.thread` | Gwint szpilek/nakrętek | M12x1.5 | — | **C** | SRC-TIREWHEELGUIDE-1999 |  |
| `wheel.tyre_od_nominal` | Średnica zewnętrzna opony 195/80 R15 (nominalna, nieobciążona) | 693.0 | mm | **D** | calc | 15 in × 25.4 = 381.0 mm; ściana = 0.80 × 195 = 156.0 mm; D = 381.0 + 2 × 156.0 = 693.0 mm |
| `eng.code` | Oznaczenie silnika | 20T2N (Rover L-Series, 'TCIE') | — | **C** | SRC-MYMOTORLIST-20T2N, SRC-RIMMER-CAT-2017:p21 | Katalog używa oznaczenia '2.0 L SERIES (TCIE) DIESEL'. Kod 20T2N z serwisu wtórnego. |
| `eng.layout` | Układ | R4, poprzecznie, wtrysk bezpośredni, turbo z intercoolerem | — | **B** | SRC-WIKI-LSERIES, SRC-MOTORCAR-LSERIES, SRC-RIMMER-CAT-2017:p34 (INTERCOOLER ASSEMBLY PCM100200) |  |
| `eng.bore` | Średnica cylindra | 84.5 | mm | **B** | SRC-WIKI-LSERIES, SRC-MOTORCAR-LSERIES, SRC-ULTIMATESPECS-7377, SRC-AUTODATA-5181 | Potwierdzone krzyżowo pojemnością: patrz eng.displacement. Wartość 84.45 daje 1992 cm3 – niezgodne z 1994 cm3. · alternatywy: 84.45 (SRC-MYMOTORLIST-20T2N) |
| `eng.stroke` | Skok tłoka | 88.9 | mm | **B** | SRC-WIKI-LSERIES, SRC-MOTORCAR-LSERIES, SRC-ULTIMATESPECS-7377, SRC-AUTODATA-5181, SRC-MYMOTORLIST-20T2N |  |
| `eng.displacement` | Pojemność skokowa | 1994 | cm3 | **B** | SRC-WIKI-LSERIES, SRC-MOTORCAR-LSERIES, calc | V = 4 × π/4 × 84.5² × 88.9 = 4 × 0.785398 × 7140.25 × 88.9 = 1 994 183 mm³ = 1994.2 cm³ (zgodne). Dla 84.45 mm: 1991.8 cm³ (niezgodne). |
| `eng.compression_ratio` | Stopień sprężania | 19.5:1 | — | **C** | SRC-WIKI-LSERIES, SRC-MOTORCAR-LSERIES, SRC-AUTODATA-5181 |  |
| `eng.valvetrain` | Rozrząd | SOHC, 2 zawory/cyl. (4 dolotowe + 4 wylotowe), popychacze hydrauliczne ×8 | — | **B** | SRC-RIMMER-CAT-2017:p21 (VALVE inlet ×4 LGH100990L, exhaust ×4 LGH100980L, TAPPET hydraulic ×8 LGR100340L), SRC-WIKI-LSERIES |  |
| `eng.firing_order` | Kolejność zapłonu (wtrysku) | 1-3-4-2 | — | **C** | SRC-MOTORCAR-LSERIES |  |
| `eng.injection_pump` | Pompa wtryskowa | Bosch VP37 (rozdzielaczowa, sterowana elektronicznie), napęd tylnym paskiem od wałka rozrządu | — | **C** | SRC-MOTORCAR-LSERIES, SRC-MYMOTORLIST-20T2N, SRC-RIMMER-CAT-2017:p22 (Rear Timing Belt & Gear) | Niektóre serwisy (auto-data) błędnie podają 'common rail' – odrzucone, bo sprzeczne z katalogiem (pompa + tylny pasek). |
| `eng.turbo` | Turbosprężarka | Garrett (AlliedSignal) GT15 / GT1549S | — | **C** | SRC-MOTORCAR-LSERIES, SRC-MYMOTORLIST-20T2N | Katalog: TURBOCHARGER ASSEMBLY (recon. exchange) PMF100490E, siłownik wastegate STC4000. |
| `eng.boost` | Ciśnienie doładowania | 14 | psi | **C** | SRC-MOTORCAR-LSERIES | 14 psi × 0.0689476 = 0.965 bar (nadciśnienie) |
| `eng.power` | Moc maksymalna | 72 kW (98 KM) @ 4200 obr/min | — | **C** | SRC-AUTODATA-5181, SRC-ULTIMATESPECS-7377 | alternatywy: 71 kW (wyniki wyszukiwania (różne serwisy)) |
| `eng.torque` | Moment maksymalny | 210 Nm @ 2000 obr/min | — | **C** | SRC-WIKI-LSERIES, SRC-MOTORCAR-LSERIES |  |
| `eng.glow_plugs` | Świece żarowe | 3 (głowica wczesna, do nr silnika 17N000186) lub 4 (głowica późniejsza) | — | **B** | SRC-RIMMER-CAT-2017:p21, SRC-RIMMER-CAT-2017:p44 (GLOW PLUG qty 3/4) | Wariant egzemplarza zależy od numeru silnika – pytanie do właściciela. |
| `eng.timing_belt` | Pasek rozrządu przedni (wałek rozrządu) / tylny (pompa wtryskowa) | przedni: 114 zębów do silnika nr 17N000186 (LHN100610), 112 zębów od nr 17N000187 (LHN100760); tylny: MVF100040 | — | **B** | SRC-RIMMER-CAT-2017:p10, SRC-RIMMER-CAT-2017:p22, SRC-THOMASPERF-BELTS | Ten sam punkt zmiany (nr silnika 17N000186/187) dotyczy śruby napinacza (M8 → M10, p22) i głowicy (3 → 4 świece żarowe, p21). Numer silnika egzemplarza rozstrzyga wariant. |
| `eng.oil_capacity` | Pojemność oleju | 4.9 | l | **C** | SRC-AUTODATA-5181, SRC-MYMOTORLIST-20T2N |  |
| `eng.coolant_capacity` | Pojemność układu chłodzenia | 7.2 | l | **C** | SRC-AUTODATA-5181 |  |
| `eng.conrod_length` | Rozstaw osi otworów korbowodu | — | mm | **E** |  | Nie znaleziono. Źródło SRC-MOTORCAR-LSERIES twierdzi, że Td5 ma te same korbowody – ślad do dalszych poszukiwań. W symulacji użyto ZAŁOŻENIA 145 mm (status D) – patrz ENGINE/README.md. |
| `eng.bore_spacing` | Rozstaw cylindrów | — | mm | **E** |  | Brak danych. W modelu CAD ZAŁOŻENIE 93 mm (status D). |
| `eng.main_journal_dia` | Średnica czopów głównych | — | mm | **E** |  |  |
| `eng.crankpin_dia` | Średnica czopów korbowych | — | mm | **E** |  |  |
| `trans.gearbox` | Skrzynia biegów | Rover PG1, 5-biegowa manualna | — | **B** | SRC-RIMMER-CAT-2017:p7, SRC-CARSALES-1999DI |  |
| `trans.ratios` | Przełożenia PG1 (1/2/3/4/5/R) | 3.25, 1.894, 1.222, 0.848, 0.649, 3.0 | :1 | **C** | SRC-LRMAN | Strona nie wskazuje silnika; przełożenia całkowite na tej stronie odpowiadają przekładni głównej 4.200 (K1.8) – zgodność z L-Series niepotwierdzona. |
| `trans.final_drive` | Przełożenie główne (w skrzyni) – L-Series | 3.647 | :1 | **D** | SRC-LANDYZONE-FD | Pojedynczy wpis na forum. |
| `trans.ird_ratios` | IRD: wejście→wałek pośredni / pośredni→półoś przednia / pośredni→wał napędowy | 0.828, 1.762, 0.553 | :1 | **C** | SRC-LRMAN | Kontrola spójności przód/tył: 0.828×1.762 = 1.4589; 0.828×0.553×3.214 = 1.4716 → różnica 0.87%. Interpretacja kierunku przełożeń niepewna – wymaga dokumentacji fabrycznej. |
| `trans.rear_diff_ratio` | Tylny most: wał napędowy → półoś | 3.214 | :1 | **C** | SRC-LRMAN |  |
| `trans.vcu` | Sprzęgło wiskotyczne (VCU) w wale napędowym | tak | — | **B** | SRC-RIMMER-CAT-2017:p59 (Viscous coupling assembly), SRC-IA-TV-572862 |  |
| `chassis.front_susp` | Zawieszenie przednie | niezależne, kolumny ze sprężyną śrubową, wahacz dolny z przegubem kulowym, stabilizator | — | **B** | SRC-RIMMER-CAT-2017:p62-63, SRC-AUTODATA-5181 |  |
| `chassis.rear_susp` | Zawieszenie tylne | niezależne, kolumny ze sprężyną śrubową, wahacz wzdłużny (trailing link), wahacz dolny, wahacz regulacyjny | — | **B** | SRC-RIMMER-CAT-2017:p64, SRC-AUTODATA-5181 |  |
| `chassis.steering` | Układ kierowniczy | zębatkowy ze wspomaganiem hydraulicznym | — | **B** | SRC-RIMMER-CAT-2017:p72-74, SRC-AUTODATA-5181 |  |
| `chassis.brakes` | Hamulce | przód: tarcze; tył: bębny; serwo podciśnieniowe z pompą próżniową | — | **B** | SRC-RIMMER-CAT-2017:p67-69, SRC-AUTODATA-5181 |  |
| `chassis.abs` | ABS | Teves Mk20 z czujnikami pasywnymi (do MY2002) | — | **C** | SRC-WM-COM | Źródło opisuje MY2001+, stwierdza 'up to 2002 MY ... TEVES Mk 20'. Zastosowanie do MY1999 prawdopodobne, niepotwierdzone. HDC: obecność w MY1999 NIEPOTWIERDZONA. |
| `hvac.refrigerant` | Czynnik i napełnienie klimatyzacji | R134a, 540 ± 25 g (wszystkie modele poza LHD KV6) | — | **C** | SRC-LRMAN |  |
| `hvac.compressor` | Sprężarka klimatyzacji | Denso, zmienna wydajność, 7 tłoczków, tarcza skośna (do MY2004); olej ND-8 | — | **C** | SRC-LRMAN |  |
| `body.sunroof` | Szyberdach | fabryczny szyberdach 5-drzwiowy (sekcja '5 Door Sunroof') | — | **B** | SRC-RIMMER-CAT-2017:p121 | Producent mechanizmu (Webasto/Inalfa/inny) – brak danych (E). Egzemplarz: uszkodzony – opis usterki potrzebny. |

Liczba wpisów wg statusu: A: 0, B: 18, C: 29, D: 2, E: 4

## Parametry modelu CAD silnika

Wartości ze statusem **D** są założeniami konstrukcyjnymi modelu (brak legalnego źródła wymiarów). Kod `ENGINE/cad/build_engine.py` zawiera ponadto drobne wymiary pomocnicze wpisane bezpośrednio (np. grubości ścianek, fazki, średnice czopów wałka rozrządu) – wszystkie mają status D.

| Parametr | Wartość | Status | Źródło / uzasadnienie |
|---|---|---|---|
| `bore` | 84.5 | **B** | specs.json:eng.bore |
| `stroke` | 88.9 | **B** | specs.json:eng.stroke |
| `cylinders` | 4 | **B** | specs.json:eng.layout |
| `firing_order` | 1, 3, 4, 2 | **C** | specs.json:eng.firing_order |
| `crank_pin_phase_deg` | 0, 180, 180, 0 | **C** | Wynika z kolejności zapłonu 1-3-4-2 dla rzędowego R4 z wałem płaskim (180°); układ wału nie potwierdzony rysunkiem. |
| `valves_per_cyl` | 2 | **B** | Katalog Rimmer s.21: zawory dolotowe ×4 (LGH100990L), wydechowe ×4 (LGH100980L) |
| `tappets` | 8 | **B** | Katalog Rimmer s.21: TAPPET, hydraulic ×8 (LGR100340L) |
| `head_bolts` | 10 | **B** | Katalog Rimmer s.21: BOLT, cylinder head to block ×10 (LDG100040L) |
| `piston_cooling_jets` | 4 | **B** | Katalog Rimmer s.21: JET ASSEMBLY, piston cooling ×4 (ERR5197) |
| `head_gasket_options` | 1.05, 1.2, 1.35 | **B** | Katalog Rimmer s.23: LVB100910/LVB100920/LVB100930 (1/2/3 otwory identyfikacyjne) |
| `head_gasket_t` | 1.2 | **D** | ZAŁOŻENIE: środkowa z 3 grubości; właściwa zależy od wystawania tłoków (pomiar) |
| `bore_spacing` | 93.0 | **D** | ZAŁOŻENIE (specs.json:eng.bore_spacing = brak danych) |
| `conrod_length` | 145.0 | **D** | ZAŁOŻENIE (specs.json:eng.conrod_length = brak danych) |
| `piston_clearance` | 0.1 | **D** | ZAŁOŻENIE: luz tłok–cylinder |
| `piston_compression_h` | 46.0 | **D** | ZAŁOŻENIE: wysokość od osi sworznia do denka |
| `piston_total_h` | 72.0 | **D** | ZAŁOŻENIE |
| `piston_bowl_d` | 42.0 | **D** | ZAŁOŻENIE: komora spalania w denku (wtrysk bezpośredni – TCIE); kształt nieznany |
| `piston_bowl_depth` | 14.0 | **D** | ZAŁOŻENIE |
| `pin_d` | 28.0 | **D** | ZAŁOŻENIE: średnica sworznia tłokowego |
| `pin_l` | 70.0 | **D** | ZAŁOŻENIE |
| `ring_count` | 3 | **C** | Typowo 3 pierścienie w dieslu; zestaw LFP101751L – liczba pierścieni w zestawie niepotwierdzona |
| `ring_widths` | 2.5, 2.0, 3.0 | **D** | ZAŁOŻENIE |
| `main_journals` | 5 | **D** | ZAŁOŻENIE: 5 łożysk głównych. Uwaga: katalog s.21 podaje 8 śrub pokryw (BDU1934L) i 8 kołków (12H4547) – układ pokryw niepotwierdzony |
| `main_journal_d` | 60.0 | **D** | ZAŁOŻENIE (specs.json:eng.main_journal_dia = brak danych) |
| `crankpin_d` | 50.0 | **D** | ZAŁOŻENIE (specs.json:eng.crankpin_dia = brak danych) |
| `journal_w` | 24.0 | **D** | ZAŁOŻENIE |
| `bearing_shell_t` | 1.8 | **D** | ZAŁOŻENIE |
| `block_skirt_z` | -70.0 | **D** | ZAŁOŻENIE: dolna płaszczyzna bloku |
| `block_width` | 190.0 | **D** | ZAŁOŻENIE |
| `block_end_margin` | 38.0 | **D** | ZAŁOŻENIE: odległość skrajnej osi cylindra od czoła bloku poza połową rozstawu |
| `head_h` | 165.0 | **D** | ZAŁOŻENIE: głowica + nośnik wałka |
| `valve_len` | 100.0 | **D** | ZAŁOŻENIE |
| `valve_stem_d` | 7.0 | **D** | ZAŁOŻENIE |
| `inlet_valve_d` | 36.0 | **D** | ZAŁOŻENIE |
| `exhaust_valve_d` | 32.0 | **D** | ZAŁOŻENIE |
| `valve_x_offset` | 15.0 | **D** | ZAŁOŻENIE: zawory w jednym rzędzie wzdłuż osi X (brak dźwigienek w katalogu → popychacze szklankowe bezpośrednio pod wałkiem; wydechowy z przodu cylindra) |
| `valve_lift` | 9.0 | **D** | ZAŁOŻENIE |
| `tappet_d` | 33.0 | **D** | ZAŁOŻENIE |
| `tappet_h` | 26.0 | **D** | ZAŁOŻENIE |
| `cam_base_r` | 17.5 | **D** | ZAŁOŻENIE |
| `cam_nose_r` | 9.0 | **D** | ZAŁOŻENIE: promień noska krzywki; z cam_base_r i valve_lift wyznacza czas otwarcia (≈244° OWK dla popychacza płaskiego) |
| `cam_lobe_w` | 14.0 | **D** | ZAŁOŻENIE: szerokość krzywki |
| `cam_shaft_d` | 26.0 | **D** | ZAŁOŻENIE |
| `spring_od` | 30.0 | **D** | ZAŁOŻENIE |
| `spring_wire` | 3.6 | **D** | ZAŁOŻENIE |
| `spring_free_l` | 42.0 | **D** | ZAŁOŻENIE |
| `spring_coils` | 6 | **D** | ZAŁOŻENIE |
| `inlet_peak_deg` | -250 | **D** | ZAŁOŻENIE: maks. wznios zaworu dolotowego 110° po GMP wymiany (względem GMP sprężania) |
| `exhaust_peak_deg` | 250 | **D** | ZAŁOŻENIE: maks. wznios zaworu wydechowego 110° przed GMP wymiany |
| `event_duration_deg` | 240 | **D** | ZAŁOŻENIE: czas otwarcia zaworu (kąt OWK) |
| `crank_gear_d` | 54.0 | **D** | ZAŁOŻENIE |
| `cam_gear_ratio` | 2.0 | **B** | Silnik 4-suwowy: wałek rozrządu obraca się z połową prędkości wału |
| `flywheel_d` | 280.0 | **D** | ZAŁOŻENIE |
| `flywheel_t` | 32.0 | **D** | ZAŁOŻENIE |
| `damper_d` | 150.0 | **D** | ZAŁOŻENIE |
| `head_bolt_d` | 11.0 | **D** | ZAŁOŻENIE |
| `head_bolt_l` | 170.0 | **D** | ZAŁOŻENIE |
| `sump_depth` | 150.0 | **D** | ZAŁOŻENIE |

Parametry CAD wg statusu: A: 0, B: 9, C: 3, D: 46, E: 0
