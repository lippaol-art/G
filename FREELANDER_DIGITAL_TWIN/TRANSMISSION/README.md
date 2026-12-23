# TRANSMISSION – sprzęgło, skrzynia, IRD, napęd

Systemy: 7 `CLU` (sprzęgło), 8 `GBX` (skrzynia biegów), 9 `IRD`, 10 `PROP` (wał napędowy), 11 `FDRV` (przedni układ
napędowy), 12 `RDRV` (tylny układ napędowy).

## Dane

| Pozycja | Wartość | Status | Uwagi |
|---|---|---|---|
| Skrzynia | Rover PG1, 5-biegowa manualna | B | |
| Przełożenia 1/2/3/4/5/R | 3,25 / 1,894 / 1,222 / 0,848 / 0,649 / 3,0 | C | źródło nie wskazuje silnika; zgodność z L-Series niepotwierdzona |
| Przełożenie główne | 3,647 | D | pojedynczy wpis na forum |
| IRD | 0,828 / 1,762 / 0,553 | C | kierunek przełożeń niepewny |
| Tylny most | 3,214 | C | |
| Sprzęgło wiskotyczne (VCU) w wale napędowym | tak | B | |

Kontrola spójności przód/tył (z `trans.ird_ratios`): 0,828 × 1,762 = 1,4589; 0,828 × 0,553 × 3,214 = 1,4716; różnica
(1,4716 − 1,4589) / 1,4589 = 0,87 %. Mała różnica jest zgodna z napędem przez VCU, ale interpretacja wymaga
dokumentacji fabrycznej – dlatego status C.

## Stan

* Geometria: brak (E).
* W katalogu (str. 60) obie kolumny przednich półosi opisano jako „2.0 TD4 / 2.5 KV6”, a jedna zawiera tłumik
  „do VIN YA999999” – właściwe pozycje dla L-Series nieustalone: 13 pozycji oznaczonych jako „niejednoznaczne
  źródło” (10 przedniego napędu i 3 elementy mocujące); nie zostały rozstrzygnięte.
* Symulacja sprzęgła, skrzyni i napędu 4×4 – w planie (`DOCUMENTATION/ROADMAP.md`, p. 6).
