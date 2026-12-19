"""Model CAD silnika: manifest ↔ GLB ↔ STEP, zależności demontażu, kinematyka, fazy rozrządu na geometrii."""
import hashlib
import json
import math
import struct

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
    assert len(manifest["instances"]) == 191 and len(parts) == 56 and len(units) == 73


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
            assert key in ("main_cap", "gudgeon_pin"), key   # w katalogu tylko w zespołach (blok / tłok)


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


def test_cam_lobes_match_valve_animation(manifest):
    """Na siatce GLB wałka: najniższy punkt krzywki nad każdym zaworem = oś − r_b − wznios(θ) (popychacz pod wałkiem)."""
    trimesh = pytest.importorskip("trimesh")
    sc = trimesh.load(str(OUT / manifest["glb"]), force="scene")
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
    """Każdy plik STEP daje się wczytać, a objętość i gabaryt zgadzają się z manifestem."""
    cq = pytest.importorskip("cadquery")
    for key, p in manifest["parts"].items():
        path = OUT / p["step"]
        assert path.is_file(), path
        shape = cq.importers.importStep(str(path)).val()
        assert abs(shape.Volume() - p["volume_mm3"]) <= max(1.0, 1e-4 * p["volume_mm3"]), key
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
