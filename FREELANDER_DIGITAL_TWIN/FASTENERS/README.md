# FASTENERS – elementy mocujące, uszczelki, łożyska, tuleje

Systemy: 27 `FAST` (elementy mocujące), 28 `SEAL` (uszczelki, łożyska, tuleje i drobne elementy).

## Zasada przypisania

Element złączny lub uszczelniający należy do systemu `FAST`/`SEAL`, a pole `host_system` w bazie wskazuje system, w
którym pracuje (np. śruba głowicy: `FAST`, host `ENG`). Dzięki temu filtr systemów i lista części nie gubią drobnych
elementów.

## W modelu 3D silnika (wymiary D)

| Typ | Instancje | System |
|---|---|---|
| Śruba głowicy (`head_bolt`) | 10 | FAST |
| Śruba korbowodu (`rod_bolt`) | 8 | FAST |
| Nakrętka korbowodu (`rod_nut`) | 8 | FAST |
| Pierścień osadczy sworznia (`pin_circlip`) | 8 | FAST |
| Tulejka główki korbowodu (`small_end_bush`) | 4 | SEAL |

Pozostałe elementy złączne i uszczelki silnika są w BOM (z numerami katalogowymi), ale bez geometrii.

## Brakujące dane

Momenty i kolejność dokręcania, klasy wytrzymałości, normy gwintów: **E** – brak legalnego źródła
(instrukcja LRL0157ENG / TOPIx). Nie wpisano wartości z pamięci ani z forów.
