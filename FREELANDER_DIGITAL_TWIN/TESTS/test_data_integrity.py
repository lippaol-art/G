"""Spójność danych: systemy, specyfikacja, źródła, BOM silnika, materiały, parametry CAD."""
import math
import re

from conftest import ROOT, load

STATUSES = set("ABCDE")
FITS = {"yes", "needs_vin", "needs_engine_no", "option_unknown", "ambiguous_source"}
ID_RE = re.compile(r"^FL-[A-Z]{2,5}-[0-9A-F]{5,}$")


def test_28_systems_numbered_and_unique(systems):
    assert len(systems) == 28
    assert [s["no"] for s in systems] == list(range(1, 29))
    assert len({s["code"] for s in systems}) == 28
    for s in systems:
        assert (ROOT / s["folder"]).is_dir(), s["folder"]


def test_displacement_matches_bore_and_stroke(specs):
    bore, stroke = specs["eng.bore"]["value"], specs["eng.stroke"]["value"]
    cc = 4 * math.pi / 4 * bore ** 2 * stroke / 1000.0          # 4 × π/4 × 84,5² × 88,9 / 1000
    assert abs(cc - 1994.2) < 0.05
    disp = specs["eng.displacement"]["value"]
    assert abs(cc - disp) < 1.0, (cc, disp)


def test_spec_confidence_and_sources(specs, sources):
    ids = {s["id"] for s in sources}
    for sid, s in specs.items():
        assert s["confidence"] in STATUSES, sid
        for ref in s.get("sources", []):
            key = ref.split(":")[0]
            assert key == "calc" or key in ids, (sid, ref)
        if s["confidence"] in ("A", "B"):
            assert s.get("sources"), f"{sid}: status {s['confidence']} bez źródła"


def test_sources_catalog_fields(sources):
    required = ["id", "name", "source", "url", "format", "license", "vehicle_fit", "part",
                "my1999_compatibility", "dimension_confidence", "downloaded", "committed", "status"]
    seen = set()
    for s in sources:
        for k in required:
            assert k in s, (s.get("id"), k)
        assert s["id"] not in seen
        seen.add(s["id"])
        if s["committed"]:
            assert s["downloaded"], s["id"]


def test_committed_downloads_present():
    for d in ("thingiverse-5824591", "thingiverse-572862", "thingiverse-2962961"):
        files = [p for p in (ROOT / "SOURCES" / "downloads" / d).rglob("*") if p.is_file()]
        assert files, d


def test_engine_bom_ids_systems_fit(engine_bom, systems):
    codes = {s["code"] for s in systems}
    items = engine_bom["items"]
    assert len(items) > 300
    ids = [i["id"] for i in items]
    assert len(ids) == len(set(ids))
    for it in items:
        assert ID_RE.match(it["id"]), it["id"]
        assert it["system"] in codes and it["host_system"] in codes, it["id"]
        assert it["fit"] in FITS, it["id"]
        assert it["part_numbers"], it["id"]
        assert it["source"]["id"] == "SRC-RIMMER-CAT-2017"
        assert isinstance(it["source"]["page_printed"], int)
        if it["fit"] != "yes":
            assert it["fit_reasons"], f"{it['id']}: status {it['fit']} bez uzasadnienia"


def test_engine_bom_key_numbers(engine_bom):
    """Numery części, na których opiera się model (z katalogu – status B)."""
    pns = {p["no"] for it in engine_bom["items"] for p in it["part_numbers"]}
    for pn in ("LCF104180", "LFL104750L", "LEF101290L", "LDF107830L", "LGC105230L", "MSC100610", "MSC100620",
               "LVB100910", "LVB100920", "LVB100930", "LHN100610", "LHN100760", "MVF100040"):
        assert pn in pns, pn


def test_materials_policy():
    m = load("DATABASE/data/materials.json")
    for key, c in m["classes"].items():
        # właściwości fizyczne tylko dla potwierdzonego gatunku – na razie żaden nie jest potwierdzony
        assert c["properties"] is None and c["properties_status"] == "E", key
    for ident in m["identified"]:
        assert ident.get("source") and ident["status"] in STATUSES, ident["part"]
        assert ident["class"] in m["classes"], ident["part"]


def test_cad_params_have_status_and_source(params, specs):
    for name, p in params.items():
        assert p["status"] in STATUSES, name
        assert p.get("source"), name
        if p["status"] in ("A", "B", "C") and p["source"].startswith("specs.json:"):
            sid = p["source"].split(":", 1)[1]
            assert sid in specs, (name, sid)
            sv = specs[sid]["value"]
            if isinstance(sv, (int, float)):
                assert sv == p["value"], (name, sid)
            elif isinstance(p["value"], list):                      # np. kolejność zapłonu "1-3-4-2"
                assert "-".join(map(str, p["value"])) == sv, (name, sid)
            else:                                                   # np. liczba cylindrów z "R4, ..."
                assert f"R{p['value']}" in sv, (name, sid)
    assert params["bore"]["status"] == "B" and params["stroke"]["status"] == "B"


def test_head_gasket_thickness_is_a_catalog_option(params):
    assert params["head_gasket_t"]["value"] in params["head_gasket_options"]["value"] or \
        params["head_gasket_t"]["value"] in [o.get("t_mm") for o in params["head_gasket_options"]["value"]
                                             if isinstance(o, dict)]


def test_wiring_schema_and_data():
    """Baza przewodów: plik danych zgodny ze schematem; schemat przyjmuje kompletny wpis i odrzuca wpis bez przekroju."""
    import copy

    import jsonschema

    schema = load("ELECTRICAL/wiring.schema.json")
    data = load("ELECTRICAL/wiring.json")
    jsonschema.Draft202012Validator.check_schema(schema)
    jsonschema.validate(data, schema)
    # przykład syntetyczny (nie są to dane pojazdu) – sprawdza tylko kształt schematu
    sample = copy.deepcopy(data)
    sample["connectors"] = [{"id": "EC-TEST-1", "oem_ref": None, "component": "ENG.ALTERNATOR", "pins": 2,
                             "location": None, "status": "E", "source": "test"}]
    sample["wires"] = [{"id": "W-TEST-1", "color": {"base": None, "tracer": None, "code": None}, "cross_section_mm2": None,
                        "from": {"connector": "EC-TEST-1", "pin": 1}, "to": {"connector": None, "pin": None, "ground_point": "?"},
                        "function": "test", "circuit": "test", "harness": None, "fuse": None, "status": "E", "source": "test"}]
    jsonschema.validate(sample, schema)
    del sample["wires"][0]["cross_section_mm2"]
    try:
        jsonschema.validate(sample, schema)
    except jsonschema.ValidationError:
        pass
    else:
        raise AssertionError("schemat przyjął przewód bez pola cross_section_mm2")
