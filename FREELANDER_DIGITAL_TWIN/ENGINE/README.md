# ENGINE – silnik Rover L-Series 2.0 TCIE (20T2N)

Osobny podprojekt silnika. Systemy: 2 `ENG`, 3 `FUEL`, 4 `LUB`, 5 `COOL`, 6 `AIRX` (pliki tych systemów są tutaj).

## Pliki

| Plik | Zawartość |
|---|---|
| `cad/params_l_series.json` | 58 parametrów wymiarowych: 9 B, 3 C, 46 D – każdy z polem `status` i `source` |
| `cad/build_engine.py` | Generator CadQuery: 56 typów części → STEP, GLB (191 instancji), manifest z zespołami demontażu |
| `data/engine_bom_l_series.json` | 341 pozycji listy części silnika z katalogu Rimmer (numery LR, ilości, strona, dopasowanie do MY1999) |
| `sim/kinematics.py` | Kinematyka tłok–korbowód–wał i wzniosy zaworów (te same wzory co animacja w przeglądarce) |
| `sim/out/kinematics_720.csv` | Wynik: 1440 wierszy (krok 0,5° OWK), położenie i prędkość tłoków, wzniosy zaworów |

Wynik CAD: `MODELS_3D/engine_l_series/` (`step/*.step`, `engine_l_series.glb`, `manifest.json`).
Tabela parametrów i statusy części: `DOCUMENTATION/SPECIFICATIONS.md`, `DOCUMENTATION/QA_STATUS.md` (generowane).

## Co jest zamodelowane (56 typów części, 191 instancji)

* **Blok i dół silnika:** blok, 5 pokryw łożysk głównych, 10 połówek panewek głównych, wał korbowy, koło zamachowe,
  miska olejowa, smok olejowy.
* **Tłoki i korbowody (×4):** tłok, 3 pierścienie, sworzeń, 2 pierścienie osadcze, korbowód z pokrywą, tulejka
  główki, 2 połówki panewek, 2 śruby i 2 nakrętki.
* **Głowica:** głowica z nośnikiem wałka, uszczelka, 10 śrub, wałek rozrządu, 8 popychaczy hydraulicznych,
  4 + 4 zawory, 8 sprężyn, 8 talerzyków, 16 połówek klinów, 8 prowadnic, 4 + 4 gniazda zaworów, pokrywa wałka,
  osłona wygłuszająca silnika.
* **Rozrząd:** przedni – koło wału, koło wałka, napinacz, rolka, pasek, koło pasowe z tłumikiem, 2 osłony; tylny
  (napęd pompy wtryskowej) – koło wałka, koło pompy, pasek.
* **Osprzęt w postaci obwiedni lub uproszczonych brył:** pompa wtryskowa, 4 wtryskiwacze, 4 świece żarowe,
  turbosprężarka, kolektor dolotowy i wydechowy, pompa oleju, filtr oleju, pompa wody, alternator z pompą
  podciśnienia, rozrusznik.

Pełna lista z numerami części: zakładka „Części” w przeglądarce lub `DOCUMENTATION/QA_STATUS.md`.

**Wszystkie bryły mają status D**: proporcje zgodne z typem silnika, ale wymiary poza średnicą cylindra i skokiem
(B) to założenia. Obwiednie osprzętu nie odwzorowują budowy wewnętrznej.

## Kinematyka (sprawdzona testami)

* skok 88,9 mm (B): GMP z = 189,45 mm, DMP z = 100,55 mm (przy założonym L = 145 mm, D);
* pojemność: 4 × π/4 × 84,5² × 88,9 = 1 994 178 mm³ = 1994,2 cm³ (katalogowo 1994 cm³, B);
* kolejność zapłonu 1-3-4-2 (C), czopy [0, 180, 180, 0]°;
* wzniosy zaworów wynikają z geometrii krzywki (popychacz płaski); test sprawdza na siatce GLB, że nosek krzywki
  naciska zawór zgodnie z animacją. Czas otwarcia z geometrii: 4·acos(8,5/17,5) = 243,76° OWK (D);
* średnia prędkość tłoka przy 4000 obr/min: 2 × 0,0889 m × 4000/60 s⁻¹ = 11,85 m/s.

## Znane niepewności

* liczba łożysk głównych (założono 5) wobec 8 śrub pokryw w katalogu (BDU1934L) – układ niepotwierdzony;
* napęd pompy wody – niepotwierdzony w źródłach projektu;
* części zależne od numeru silnika (punkt zmiany 17N000186/17N000187): pasek 114 zębów (LHN100610) lub 112 zębów
  (LHN100760), 3 lub 4 świece żarowe, śruba napinacza M8 lub M10. Model pokazuje wariant od 17N000187 (4 świece,
  pasek LHN100760) – to założenie (D), przyjęte tylko po to, by nie łączyć części z dwóch wariantów; rozstrzygnie je
  numer silnika (pytanie 2);
* momenty dokręcania, luzy, masy części: E.

## Przebudowa

```
python ENGINE/cad/build_engine.py            # STEP + GLB + manifest (ok. 9 s)
python ENGINE/cad/build_engine.py --no-step  # tylko GLB + manifest
python ENGINE/sim/kinematics.py --rpm 4000 --plot
python DATABASE/tools/build_all.py           # cały łańcuch: katalog → BOM → CAD → baza → dokumentacja
```
