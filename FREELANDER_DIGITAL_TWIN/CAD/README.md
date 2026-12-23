# CAD – konwencje wspólne

Ten folder nie powiela plików. Bryły STEP silnika powstają w `MODELS_3D/engine_l_series/step/` z generatora
`ENGINE/cad/build_engine.py` (CadQuery 2.8 / Open CASCADE 7.9; nagłówek plików: `AUTOMOTIVE_DESIGN`, czyli STEP AP214).

## Konwencje dla kolejnych systemów

* jednostka: mm; układ współrzędnych zespołu opisany w manifeście (pole `frame`);
* jedna bryła na typ części, instancje przez transformacje (bez kopii geometrii);
* każdy wymiar jako parametr w pliku `params_*.json` z polami `value`, `status` (A–E) i `source`; status części =
  najsłabszy status użytego wymiaru; wymiary bez źródła = D (założenie), nigdy A;
* nazwy: klucz typu `snake_case`, ID instancji `<SYSTEM>.<CZĘŚĆ>.<n>`, węzeł glTF z `_` zamiast `.`;
* eksport: STEP (wymiana z programami CAD), GLB (podgląd), manifest JSON (powiązania z BOM, zespoły demontażowe,
  kinematyka);
* test ponownego wczytania STEP (objętość i wymiary obwiedni) – wzór w `TESTS/test_cad_model.py`.

Tu trafią wspólne biblioteki (np. elementy złączne według norm), gdy powstaną kolejne systemy.
