# REFERENCE_PHOTOS – zdjęcia referencyjne

## `commons/` (w repozytorium)

7 zdjęć Freelandera I sprzed faceliftingu z Wikimedia Commons, na wolnych licencjach (CC BY 2.0, CC BY-SA 4.0, CC0,
domena publiczna). Autorzy, licencje i linki: `commons/ATTRIBUTION.md`; metadane: `commons/index.json`.
Zdjęcia pokazują inne egzemplarze (głównie brytyjskie, RHD) – służą do rozpoznania kształtów i wyposażenia, nie do
wymiarów (status C/D, brak skali).

Pobieranie i uzupełnianie (respektuje limity zapytań Commons i nagłówek Retry-After):

```
python REFERENCE_PHOTOS/fetch_commons.py --dry-run                      # lista plików w kategorii
python REFERENCE_PHOTOS/fetch_commons.py --match "Freelander LHD"       # wybrane pliki
```

Jedno wybrane zdjęcie („Land Rover Freelander LHD.jpg”) nie zostało pobrane – serwer zwrócił HTTP 429 (limit
zapytań).

## `owner/` (tylko lokalnie – w `.gitignore`)

Miejsce na zdjęcia Twojego egzemplarza. Nie trafiają do publicznego repozytorium, bo mogą pokazywać VIN, numer
rejestracyjny lub inne dane. Proponowane nazwy: `<SYSTEM>_<opis>_<nr>.jpg`, np. `ENG_komora_z_gory_01.jpg`,
`SUNR_mechanizm_01.jpg`. Miarka lub linijka w kadrze pozwala odczytać wymiary (status C zamiast D).
