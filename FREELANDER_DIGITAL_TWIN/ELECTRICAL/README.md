# ELECTRICAL – instalacja elektryczna i oświetlenie

Systemy: 18 `ELEC` (instalacja elektryczna), 25 `LAMP` (oświetlenie).

## Pliki

* `wiring.schema.json` – schemat bazy przewodów (JSON Schema 2020-12). Przewód: ID, kolor (podstawowy, pasek, kod ze
  źródła), przekrój [mm²], początek i koniec (złącze + pin / splot / punkt masy), funkcja, obwód, wiązka,
  bezpiecznik, status A–E, źródło. Złącze: ID, oznaczenie producenta, element, liczba pinów, położenie, status, źródło.
* `wiring.json` – dane: **0 przewodów, 0 złączy (E)**. Projekt nie ma schematów elektrycznych MY1999, dlatego nie
  wpisano żadnego koloru ani przekroju.
* Test `TESTS/test_data_integrity.py::test_wiring_schema_and_data` sprawdza dane względem schematu.

## Stan

* W modelu silnika z elektryki są tylko obwiednie alternatora i rozrusznika (D).
* Wiązki występują w katalogu części jako pozycje BOM (lokalna baza), bez przebiegu przewodów.

## Potrzebne

Schematy elektryczne MY1999 (Electrical Library – Land Rover TOPIx lub wydanie drukowane) albo zdjęcia złączy i
przewodów egzemplarza (dane ze zdjęć: status C, z opisem w polu `source`).
