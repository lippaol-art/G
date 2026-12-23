# BODY – nadwozie, drzwi, szyby, szyberdach

Systemy: 1 `BODY` (nadwozie i konstrukcja), 22 `DOOR` (drzwi i zamki), 23 `GLASS` (szyby i mechanizmy szyb),
24 `SUNR` (szyberdach).

## Stan

* **Geometria: brak (E).** Przeglądarka pokazuje tylko obrys pojazdu z gabarytów całkowitych (C): długość 4382,
  szerokość 1805, wysokość 1757 mm, rozstaw osi 2555 mm (`DATABASE/data/specs.json`, klucze `veh.*`). To nie jest
  model nadwozia.
* **Lista części:** pozycje katalogu Rimmer dla tej wersji są w lokalnej bazie (`DATABASE/build/`, poza repozytorium
  ze względu na prawa autorskie katalogu); liczby pozycji według systemów: `DOCUMENTATION/QA_STATUS.md`.
* **Lakier:** szary (informacja właściciela); kod lakieru nieznany – pytanie 3 w `DOCUMENTATION/QUESTIONS_FOR_OWNER.md`.
  Zderzaki MY1999 „Hatton Grey” (B, `veh.ident.bumpers`).
* **Szyberdach:** fabryczny (B, sekcja katalogu „5 Door Sunroof”, `body.sunroof`); w tym egzemplarzu niesprawny.
  Rodzaj (elektryczny/ręczny) i objawy usterki – pytanie 8. Przy rekonstrukcji nadwozia ma pierwszeństwo.

## Źródła do wykorzystania

* Model siatkowy CC BY 4.0 „Land Rover Freelander MK1 (L314) 1997-2006” (`SRC-SKF-5B905383`, autor
  szymonpasterczyk / Merc_TV) – **pobrany lokalnie 2026-12-22 i odrzucony jako geometria nadwozia**:
  * przód (reflektory z okrągłymi wkładami, inna atrapa i zderzak) różni się od zdjęcia egzemplarza z 1998 r.
    w `REFERENCE_PHOTOS/commons/` i odpowiada wersji po liftingu (ocena wizualna, niepotwierdzona dokumentem);
  * koła: 6-ramienne felgi aluminiowe zamiast felg stalowych 15x5.5 (`wheel.rim`, C);
  * wymiary po przeskalowaniu do rozstawu osi 2555 mm (skala 2555 / 7,8945 j. = 323,64 mm/j.): rozstaw kół przód
    1535 mm (źródło 1534), tył 1559 mm (źródło 1545), długość 4521 mm (źródło 4382, +3,2%), szerokość nadwozia
    1962 mm (źródło 1805, +8,7%) – model artystyczny, nie wymiarowy;
  * nazwy części utracone (siatki `imagetostl_mesh0_mat…`), pochodzenia siatki nie da się zweryfikować.

  Pobranie (token darmowego konta Sketchfab): `python SOURCES/fetch_sources.py --only sketchfab_l314`; plik zostaje
  poza repozytorium.
* 7 zdjęć z Wikimedia Commons (`REFERENCE_PHOTOS/commons/`): wersje przedliftowe, w większości brytyjskie (RHD).
* Raport NHTSA 4617 (FMVSS 201U, Freelander 2004, rynek USA) – skan 129 stron, pobierany skryptem, nieprzetworzony
  (OCR w planie). Inny rocznik i rynek: dane co najwyżej C.

## Zasada

Panele nadwozia rekonstruować dopiero po uzyskaniu wymiarów (pomiary, zdjęcia z punktami odniesienia, dokumentacja).
Kształt odczytany ze zdjęć bez skali ma status D.
