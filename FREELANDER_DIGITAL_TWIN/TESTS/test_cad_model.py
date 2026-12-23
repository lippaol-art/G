"""Model CAD silnika: manifest ↔ źródła ↔ GLB ↔ STEP, raport kolizji, zależności demontażu, kinematyka, fazy rozrządu."""
import hashlib
import json
import math
import shutil
import struct
import subprocess

import numpy as np
import pytest

from conftest import ROOT

OUT = ROOT / "MODELS_3D" / "engine_l_series"


def glb_json(path):
    data = path.read_bytes()
    magic, ver, length = struct.unpack_from("<4sII", data, 0)
    assert magic == b"glTF" and ver == 2 and length == len(data)
    clen, ctype = struct.unpack_from("<I4s", data, 12)
    assert ctype == b"JSON"
    return json.loads(data[20:20 + clen])


def load_glb_scene(manifest, tmp_path):
    """Scena trimesh z GLB modelu; GLB skompresowany (EXT_meshopt_compression) najpierw rozpakowuje
    ENGINE/cad/glb_meshopt.mjs --decode tym samym dekoderem, którego używa przeglądarka."""
    trimesh = pytest.importorskip("trimesh")
    glb = OUT / manifest["glb"]
    if "EXT_meshopt_compression" in glb_json(glb).get("extensionsUsed", []):
        node = shutil.which("node")
        if not node:
            pytest.skip("GLB skompresowany, a Node.js niedostępny")
        plain = tmp_path / "plain.glb"
        subprocess.run([node, str(ROOT / "ENGINE" / "cad" / "glb_meshopt.mjs"), "--decode", str(glb), str(plain)], check=True)
        glb = plain
    return trimesh.load(str(glb), force="scene")


def test_glb_encoding_declared(manifest):
    """Kodowanie GLB opisane w manifeście zgadza się z plikiem; kompresja nie psuje dokładności (≤ 0,002 mm)."""
    enc, g = manifest["glb_encoding"], glb_json(OUT / manifest["glb"])
    if "EXT_meshopt_compression" in enc["encoding"]:
        assert {"EXT_meshopt_compression", "KHR_mesh_quantization"} <= set(g["extensionsRequired"])
        assert enc["max_position_error_mm"] <= 0.002 and enc["meshes"] == len(g["meshes"]) == manifest["stats"]["part_types"]
        assert enc["max_normal_error_deg"] <= 0.2                                   # normalne z powierzchni CAD (int16)
    else:
        assert "EXT_meshopt_compression" not in g.get("extensionsUsed", [])


def test_manifest_instances_consistent(manifest):
    parts, units = manifest["parts"], manifest["units"]
    seen, nodes = set(), set()
    for i in manifest["instances"]:
        assert i["id"] not in seen
        seen.add(i["id"])
        assert i["node"] not in nodes and "." not in i["node"]
        nodes.add(i["node"])
        assert i["part"] in parts, i["id"]
        assert i["unit"] in units, i["id"]
        if i["parent"]:
            assert i["parent"] in seen, f"{i['id']}: rodzic po dziecku"
    st = manifest["stats"]
    assert (len(manifest["instances"]), len(parts), len(units)) == (st["instances"], st["part_types"], st["units"])
    assert len(manifest["instances"]) >= 500 and len(parts) >= 190 and len(units) >= 110


def test_manifest_matches_current_sources(manifest):
    """Manifest (i GLB) wygenerowano z bieżących plików CAD/parametrów – inaczej trzeba uruchomić build_engine.py."""
    pytest.importorskip("cadquery")
    import sys
    sys.path.insert(0, str(ROOT / "ENGINE" / "cad"))
    import assembly
    assert manifest["source_sha256"] == assembly.source_hash()


def test_interference_report_current_and_clean(manifest):
    """Raport kontroli kolizji dotyczy tych samych źródeł co manifest i nie zawiera kolizji, błędów ani zbyt cienkich ścianek."""
    rep = json.loads((OUT / "interference_report.json").read_text(encoding="utf-8"))
    assert rep["source_sha256"] == manifest["source_sha256"]
    assert rep["passed"] is True
    assert set(rep["stages"]) >= {"static", "probe", "mates", "moving", "mesh", "walls"}
    assert not rep["invalid_shapes"]
    assert rep["edge_gaps"]["limit_mm"] <= 0.01 and rep["edge_gaps"]["over_limit"] == []
    for stage, key in (("static", "collisions"), ("static", "errors"), ("probe", "failures"), ("probe", "errors"),
                       ("mates", "failures"), ("mates", "errors"), ("moving", "collisions"), ("moving", "errors"),
                       ("mesh", "collisions"), ("mesh", "head_overlaps"), ("mesh", "mate_overlaps"),
                       ("mesh", "fasteners_without_thread"), ("mesh", "errors"), ("walls", "failures")):
        assert rep[stage][key] == [], (stage, key, rep[stage][key][:3])
    # etapy naprawdę objęły złożenie (pusty etap też nie ma błędów): każde złącze z rdzeniem, wszystkie typy części i pary
    n_fast = sum(1 for i in manifest["instances"] if manifest["parts"][i["part"]].get("fastener_core_probe_mm"))
    assert rep["mesh"]["fasteners"] == n_fast and n_fast >= 150
    assert rep["mesh"]["meshes"] >= len(manifest["parts"])
    assert rep["mates"]["pairs_tested"] > 100 and rep["mates"]["pairs_threaded_in_mesh_stage"] > 200
    assert rep["mesh"]["pairs_theta0"] >= rep["static"]["pairs_tested"] + rep["mates"]["pairs_tested"]
    assert rep["mesh"]["pairs_moving_poses"] > 1000
    assert rep["valve_spring"]["ok"] and rep["valve_spring"]["coil_bind_margin_mm"] > 0.5
    assert manifest["interference"]["passed"] is True


def test_glb_matches_manifest(manifest):
    glb = OUT / manifest["glb"]
    assert hashlib.sha256(glb.read_bytes()).hexdigest() == manifest["glb_sha256"]
    g = glb_json(glb)
    names = {n.get("name") for n in g["nodes"]}
    assert manifest["glb_root_node"] in names
    missing = [i["node"] for i in manifest["instances"] if i["node"] not in names]
    assert not missing, missing
    # instancjonowanie: jedna siatka na typ części (bez duplikatów geometrii)
    assert len(g["meshes"]) == len(manifest["parts"])
    root = next(n for n in g["nodes"] if n.get("name") == manifest["glb_root_node"])
    m = np.array(root["matrix"]).reshape(4, 4).T
    # (x, y, z)_silnik [mm] → (x, z, −y)_glTF [m]
    assert np.allclose(m[:3, :3] @ np.array([0, 1, 0]), [0, 0, -0.001])
    assert np.allclose(m[:3, :3] @ np.array([0, 0, 1]), [0, 0.001, 0])


def test_part_types_have_bom_link_or_reason(manifest):
    for key, p in manifest["parts"].items():
        assert p["qa_status"] in "ABCDE" and p["qa_reason"], key
        assert p["qa_status"] != "A", f"{key}: status A bez dowodu wymiarowego"
        assert p["function_pl"], key
        if not p["bom_id"]:
            assert p["bom_note"], f"{key}: brak powiązania z katalogiem i brak wyjaśnienia (bom_note)"


def test_every_part_has_known_system(manifest, systems):
    codes = {s["code"] for s in systems}
    for key, p in manifest["parts"].items():
        assert p["system"] in codes, f"{key}: system {p['system']!r}"
        if p["bom_id"]:
            assert p["system_source"] == "bom", key


def _closure(units, u):
    out, stack = set(), list(units[u]["requires_removed"])
    while stack:
        r = stack.pop()
        if r not in out:
            out.add(r)
            stack.extend(units[r]["requires_removed"])
    return out


def test_disassembly_graph_acyclic_and_complete(manifest):
    units = manifest["units"]
    for u in units:
        assert u not in _closure(units, u), f"cykl zależności przy {u}"
    removed, order = set(), []
    while True:
        ready = [u for u in units if u != "U-BLOCK" and u not in removed
                 and all(r in removed for r in units[u]["requires_removed"])]
        if not ready:
            break
        removed.update(ready)
        order.extend(ready)
    assert removed == set(units) - {"U-BLOCK"}


def test_children_in_other_units_are_removed_first(manifest):
    units, inst = manifest["units"], {i["id"]: i for i in manifest["instances"]}
    for i in inst.values():
        if i["parent"] and inst[i["parent"]]["unit"] != i["unit"]:
            assert i["unit"] in _closure(units, inst[i["parent"]]["unit"]), i["id"]


def test_head_requires_all_head_bolts(manifest):
    req = set(manifest["units"]["U-HEAD"]["requires_removed"])
    assert {f"U-HEADBOLT-{k:02d}" for k in range(1, 11)} <= req


def test_piston_diameter_and_kinematics(manifest, params):
    k = manifest["kinematics"]
    pist = manifest["parts"]["piston"]["bbox_mm"]
    d = params["bore"]["value"] - params["piston_clearance"]["value"]          # 84,5 − 0,10 = 84,40
    assert abs(pist[0] - d) < 0.02 and abs(pist[1] - d) < 0.02
    assert abs(2 * k["crank_radius_mm"] - 88.9) < 1e-9
    assert abs(k["deck_z_mm"] - (k["crank_radius_mm"] + k["conrod_length_mm"] + k["compression_height_mm"])) < 1e-9
    R, L = k["crank_radius_mm"], k["conrod_length_mm"]
    z = [R * math.cos(math.radians(a)) + math.sqrt(L * L - (R * math.sin(math.radians(a))) ** 2) for a in range(0, 360)]
    assert abs(max(z) - min(z) - 88.9) < 1e-9


def lift(k, kind, cyl, theta):
    tdc = 180 * k["firing_order"].index(cyl)
    peak = k["inlet_peak_deg"] if kind == "inlet" else k["exhaust_peak_deg"]
    d = ((theta - (tdc + peak)) % 720 + 720) % 720
    if d > 360:
        d -= 720
    rb, rn, h = k["cam_base_r_mm"], k["cam_nose_r_mm"], k["valve_lift_mm"]
    return max(0.0, (rb + h - rn) * math.cos(math.radians(d / 2)) - (rb - rn))


def test_valve_events(manifest):
    k = manifest["kinematics"]
    assert abs(k["event_duration_geom_deg"] - k["event_duration_deg"]) < 5.0
    for c in (1, 2, 3, 4):
        tdc = 180 * k["firing_order"].index(c)
        assert lift(k, "inlet", c, tdc) == 0 and lift(k, "exhaust", c, tdc) == 0      # GMP sprężania: zamknięte
        assert lift(k, "inlet", c, tdc + 360) > 0 and lift(k, "exhaust", c, tdc + 360) > 0   # GMP wymiany: przekrycie


def test_cam_lobes_match_valve_animation(manifest, tmp_path):
    """Na siatce GLB wałka: najniższy punkt krzywki nad każdym zaworem = oś − r_b − wznios(θ) (popychacz pod wałkiem)."""
    sc = load_glb_scene(manifest, tmp_path)
    k = manifest["kinematics"]
    cam = next(i for i in manifest["instances"] if i["role"] == "cam")
    m_world, gname = sc.graph.get(cam["node"])
    m_root, _ = sc.graph.get(manifest["glb_root_node"])
    m_local = np.linalg.inv(m_root) @ m_world
    assert np.allclose(m_local[:3, 3], cam["pos_mm"], atol=1e-6) and np.allclose(m_local[:3, :3], np.eye(3), atol=1e-9)
    v = np.asarray(sc.geometry[gname].vertices)
    for valve in (i for i in manifest["instances"] if i["role"] == "valve"):
        xv = valve["pos_mm"][0]
        sel = v[np.abs(v[:, 0] - xv) < 7.5]          # krzywka: ściany czołowe w x = xv ± 7 (cam_lobe_w = 14)
        for theta in range(0, 720, 15):
            a = math.radians(theta / 2.0)                                 # obrót wałka wokół +X
            z = sel[:, 1] * math.sin(a) + sel[:, 2] * math.cos(a) + cam["pos_mm"][2]
            expected = k["cam_axis_z_mm"] - k["cam_base_r_mm"] - lift(k, valve["valve_kind"], valve["cyl"], theta)
            assert abs(z.min() - expected) < 0.25, (valve["id"], theta, z.min(), expected)


def test_step_files_reimport(manifest):
    """Każdy plik STEP daje się wczytać, a objętość i gabaryt zgadzają się z manifestem (pliki STEP generuje lokalnie
    `build_engine.py --step`; nie są w repozytorium)."""
    cq = pytest.importorskip("cadquery")
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    if not (OUT / "step").is_dir() or not any((OUT / "step").glob("*.step")):
        pytest.skip("brak lokalnych plików STEP (uruchom build_engine.py --step)")
    for key, p in manifest["parts"].items():
        path = OUT / p["step"]
        assert path.is_file(), path
        objs = cq.importers.importStep(str(path)).vals()
        shape = objs[0] if len(objs) == 1 else cq.Compound.makeCompound(objs)
        props = GProp_GProps()                       # całkowanie dokładne (jak w build_engine.precise_volume)
        BRepGProp.VolumeProperties_s(shape.wrapped, props, 1e-6, False)
        assert abs(props.Mass() - p["volume_mm3"]) <= max(0.01, 1e-5 * p["volume_mm3"]), (key, props.Mass(), p["volume_mm3"])
        bb = shape.BoundingBox()
        assert np.allclose([bb.xlen, bb.ylen, bb.zlen], p["bbox_mm"], atol=0.05), key


def test_every_3d_instance_links_to_bom_item_with_geometry_status(manifest):
    """Każda pozycja BOM, do której odwołuje się instancja 3D, ma powiązanie z bryłą i status geometrii ≠ E."""
    from conftest import load

    bundle = load("GAME/data/twin_bundle.json")
    eb = bundle["engine_bom"]
    items = {it["id"]: it for it in (eb["items"] if isinstance(eb, dict) else eb)}
    for inst in manifest["instances"]:
        if not inst["bom_instance"]:
            continue
        it = items[inst["bom_instance"].split("#")[0]]
        assert inst["part"] in (it.get("cad_parts") or []), inst["id"]
        assert it["qa_status"] != "E", inst["id"]


def test_fastener_bom_items_not_overused(manifest):
    """Pozycja katalogu ze złączem (system FAST) nie ma więcej egzemplarzy 3D niż jej ilość w katalogu. Wykrywa błędne
    powiązania numerów występujących w kilku pozycjach (np. 4378449: pokrywa pompy cieczy ×5 i pokrywy chłodnicy
    oleju ×6). Wyjątek: śruby i kołki pokryw łożysk głównych – katalog 8, model 10 (rozbieżność opisana
    w ENGINE/README.md, „Znane niepewności”)."""
    from collections import Counter

    from conftest import load

    eb = load("GAME/data/twin_bundle.json")["engine_bom"]
    items = {it["id"]: it for it in (eb["items"] if isinstance(eb, dict) else eb)}
    used = Counter(i["bom_instance"].split("#")[0] for i in manifest["instances"] if i["bom_instance"])
    known = {"BDU1934L", "12H4547"}
    over = []
    for bom_id, n in used.items():
        it = items[bom_id]
        if it["system"] != "FAST" or known & {q["no"] for q in it["part_numbers"]}:
            continue
        try:
            qty = int(it["qty"])
        except (TypeError, ValueError):
            continue
        if n > qty:
            over.append((bom_id, it["name_en"], n, qty))
    assert not over, over


def test_fastener_probes_and_materials(manifest):
    """Złącza mają opis rdzenia trzpienia do kontroli (promień > 0, zakres osiowy zaczyna się pod powierzchnią oporową;
    nad nią sięga tylko u szpilek, których część wystająca przechodzi przez mocowane części); klasy materiałów znane."""
    mats = json.loads((ROOT / "DATABASE" / "data" / "materials.json").read_text(encoding="utf-8"))
    known = set(mats["classes"])
    for key, p in manifest["parts"].items():
        assert p["material_class"] in known, (key, p["material_class"])
        pr = p.get("fastener_core_probe_mm")
        if pr:
            assert pr["r"] > 0 and pr["z0"] < min(pr["z1"], 0.0), key
            if pr["z1"] > 0.0:                       # część wystająca sprawdzana tylko u szpilek (brak łba)
                assert "stud" in p["name_en"].lower(), key
