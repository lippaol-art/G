# Plan dalszych prac

Kolejność według wpływu na dokładność. Każdy krok kończy się testem i aktualizacją statusów.

## 1. Dane egzemplarza (wymaga odpowiedzi właściciela)
* VIN i numer silnika → rozstrzygnięcie 17 pozycji listy części; wyposażenie i kolory → 192 pozycje „opcja”.
* Pomiary: rozstaw cylindrów (między wtryskiwaczami), koło pasowe, rozstaw osi → status C/B zamiast D.
* Zdjęcia komory silnika i podwozia → rekonstrukcja osprzętu i zawieszenia (C).

## 2. Dokumentacja legalna
* LRL0157ENG (remont silnika L-Series), instrukcja warsztatowa MY1998–2000, schematy elektryczne MY1999 – zakup
  lub dostęp TOPIx; po ich uzyskaniu wymiary silnika przechodzą na A, procedury demontażu z D na A, dochodzą
  momenty dokręcania i luzy.
* OCR raportu NHTSA 4617 (wnętrze, słupki) – dane C dla wnętrza.

## 3. Silnik – uzupełnienie
* Gotowe (2026-12-22): góra silnika według zdjęcia właściciela – osłona, pokrywa wałka, głowica z wtryskiwaczami
  z przodu, kolektor dolotowy z kanałem i przewodem, odpowietrzenie, bagnet.
* Gotowe (2026-12-23): kolektor wydechowy ERR6154 z tulejkami, nakrętkami i śrubami.
* Następne: turbosprężarka z przewodami oleju i spływem do
  miski (ERR6511L/LPY100100L), EGR, wspornik kanału dolotowego LKF100750L.
* Szyna paliwowa PEP103060 z przewodami, węże chłodzenia, wiązka i czujniki silnika, chłodnica powietrza.
* Napęd osprzętu, alternator z pompą podciśnienia, rozrusznik, pompa wspomagania, sprężarka klimatyzacji, łapy silnika.
* Pompa wtryskowa VP37 – wnętrze (wymaga zdjęć/rysunków).
* Różnica w ilości śrub pokryw łożysk głównych (katalog: 8 × BDU1934L i 8 × 12H4547, model: 5 pokryw × 2).

## 4. Pozostałe systemy (geometria od zera)
* Napęd: sprzęgło, PG1, IRD, wał napędowy z VCU, tylny most, półosie (najpierw dane z katalogu + zdjęcia).
* Podwozie: zawieszenie, układ kierowniczy, hamulce, ABS (Teves Mk20), koła.
* Nadwozie: po pobraniu modelu CC BY (Sketchfab, wymaga tokenu) – skalowanie do wymiarów C i podział na części;
  drzwi, szyby, szyberdach (priorytet: jest uszkodzony), oświetlenie, wnętrze.

## 5. Instalacja elektryczna
* Struktura danych gotowa: `ELECTRICAL/wiring.schema.json` (przewód: ID, kolor, przekrój, początek, koniec,
  funkcja, obwód, status, źródło). Wpisy przewodów wymagają schematów MY1999 – bez nich status E.
* Wizualizacja obwodów w przeglądarce (podświetlanie trasy) po wprowadzeniu danych.

## 6. Symulacja
* Gotowe: kinematyka korbowo-tłokowa i rozrządu (`ENGINE/sim/kinematics.py`, animacja w przeglądarce).
* Dalej: obieg oleju i chłodziwa (sieć przepływów), układ paliwowy, doładowanie, sprzęgło/skrzynia/napęd 4×4
  z VCU, hamulce i ABS, klimatyzacja – modele 0D/1D; awarie (np. zerwany pasek rozrządu, zużyta panewka,
  uszkodzona uszczelka pod głowicą, zatarta pompa) jako scenariusze z jawnymi założeniami. Parametry fizyczne
  wymagają danych (obecnie E) – wyniki będą miały status najsłabszego wejścia.

## 7. Narzędzia
* Instalator offline dla Windows (folder przenośny już działa), eksport raportów (PDF), edytor statusów QA.
