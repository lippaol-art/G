#!/usr/bin/env python3
"""
Eksport modelu silnika L-Series 2.0 Di (20T2N) – Freelander I MY1999 – ze złożenia ENGINE/cad/assembly.py.

Wejście:
    ENGINE/cad/assembly.py               – typy części, instancje, jednostki demontażu (jedyne źródło złożenia)
    ENGINE/cad/parts_*.py, fasteners.py, cadlib.py, engine_layout.py – geometria
    ENGINE/cad/params_l_series.json      – wymiary (w większości ZAŁOŻENIA, status D)
    DATABASE/data/specs.json             – średnica, skok (status B)
    ENGINE/data/engine_bom_l_series.json – numery części → pozycje katalogu (BOM)
Wyjście (MODELS_3D/engine_l_series/):
    engine_l_series.glb  – glTF 2.0 (Y w górę, metry): jedna siatka na typ części (bez duplikatów geometrii),
                           węzły instancji w hierarchii rodzic → dziecko (np. śruby koła zamachowego pod kołem, koło pod wałem);
                           skompresowany przez ENGINE/cad/glb_meshopt.mjs (EXT_meshopt_compression, Node.js) – pozycje
                           float32 z błędem ≤ 0,002 mm; bez Node.js zapisywany jest GLB nieskompresowany
    manifest.json        – typy części (BOM, materiał, QA, gabaryt, objętość), instancje (położenie względem rodzica,
                           obrót Eulera Z·Y·X, rola animacji), jednostki demontażu, kinematyka, systemy jeszcze pominięte
    step/<typ>.step      – tylko z opcją --step: bryły typów części (generowane lokalnie; katalog poza repozytorium,
                           bo komplet waży kilkadziesiąt MB i jest w pełni odtwarzalny tym skryptem)

Uruchomienie:  python ENGINE/cad/build_engine.py [--step] [--workers 4] [--cache KATALOG]
Geometria to rekonstrukcja przybliżona (status D) wszędzie tam, gdzie wymiar nie ma źródła – patrz qa_reason części.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import multiprocessing as mp
import shutil
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

import cadquery as cq
import numpy as np
import trimesh

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import assembly as A          # noqa: E402
import engine_layout as E     # noqa: E402
from engine_layout import v   # noqa: E402

ROOT = HERE.parents[1]
OUT = ROOT / "MODELS_3D" / "engine_l_series"
ROOT_NODE = "ENGINE_L_SERIES"
Z_UP_TO_Y_UP = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1]], dtype=float)

# klasa materiału → kolor wizualny (RGBA, sRGB – jak na ekranie), metaliczność i chropowatość PBR; barwy są umowne (D),
# właściwości fizyczne: DATABASE/data/materials.json. glTF wymaga barwy liniowej – przelicza ją linear_rgba().
MAT = {
    "cast_iron": ((0.45, 0.46, 0.47, 1.0), 0.35, 0.62),
    "cast_iron_exhaust": ((0.43, 0.36, 0.31, 1.0), 0.25, 0.78),
    "aluminium": ((0.82, 0.83, 0.85, 1.0), 0.75, 0.46),
    "steel": ((0.74, 0.75, 0.77, 1.0), 0.85, 0.36),
    "steel_dark": ((0.42, 0.43, 0.45, 1.0), 0.75, 0.46),
    "copper": ((0.86, 0.60, 0.45, 1.0), 0.90, 0.34),
    "rubber": ((0.15, 0.15, 0.155, 1.0), 0.0, 0.82),
    "plastic": ((0.23, 0.23, 0.24, 1.0), 0.0, 0.56),
    "plastic_yellow": ((0.95, 0.72, 0.06, 1.0), 0.0, 0.42),
    "composite": ((0.52, 0.47, 0.34, 1.0), 0.0, 0.72),
    "bearing": ((0.80, 0.67, 0.44, 1.0), 0.85, 0.34),
}


def linear_rgba(rgba):
    """sRGB (0–1) → liniowe RGBA 0–255 dla pola baseColorFactor (glTF 2.0: współczynnik barwy jest liniowy)."""
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgba[:3]]
    return [int(round(255 * c)) for c in (*lin, rgba[3])]


FUNCTION_SOURCE = ("Opis funkcji z ogólnej wiedzy o budowie silników wysokoprężnych (nie z dokumentacji producenta); "
                   "interpretacje oznaczono w tekście.")

engine_bom = json.load(open(ROOT / "ENGINE/data/engine_bom_l_series.json", encoding="utf-8"))["items"]
BOM_BY_PN: dict[str, dict] = {}
for _it in engine_bom:
    for _pn in _it["part_numbers"]:
        BOM_BY_PN.setdefault(_pn["no"], _it)


def log(*a):
    print(*a, flush=True)


# ----------------------------------------------------------------------------------------------
# Macierze → (położenie, kąty Eulera) jak w przeglądarce: three.js Euler 'ZYX' ⇒ R = Rz·Ry·Rx
# ----------------------------------------------------------------------------------------------
def euler_zyx(R):
    sb = -R[2, 0]
    sb = max(-1.0, min(1.0, sb))
    b = math.asin(sb)
    if abs(sb) < 1.0 - 1e-12:
        a = math.atan2(R[2, 1], R[2, 2])
        c = math.atan2(R[1, 0], R[0, 0])
    else:                                       # blokada przegubu: Ry = ±90°, cały obrót wokół X
        a = math.atan2(-R[1, 2], R[1, 1])
        c = 0.0
    return [math.degrees(a), math.degrees(b), math.degrees(c)]


def rot_from_euler(deg):
    return A.Rm("z", deg[2])[:3, :3] @ A.Rm("y", deg[1])[:3, :3] @ A.Rm("x", deg[0])[:3, :3]


def clean(x, nd):
    r = round(float(x), nd)
    return 0.0 if r == 0 else r


def node_name(iid):
    """Nazwa węzła glTF: three.js usuwa z nazw znaki . : / [ ] – stosujemy '_'."""
    return iid.replace(".", "_")


# ----------------------------------------------------------------------------------------------
# Siatki (procesy potomne)
# ----------------------------------------------------------------------------------------------
_CACHE_DIR = None
_STEP_DIR = None


def tess_params(diag):
    """Tolerancja triangulacji: 0,02 mm dla drobnych części (śruby, kliny), do 0,08 mm dla dużych odlewów."""
    return min(0.08, max(0.02, 0.0012 * diag)), 0.25


def precise_volume(shp, eps=1e-6):
    """Objętość z całkowania o zadanej dokładności względnej (domyślne Shape.Volume() przy powierzchniach B-spline
    myli się o 10⁻⁴…10⁻³ – np. blok o ok. 10 mm³, termostat ze sprężyną o 1,3 mm³)."""
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shp.wrapped, props, eps, False)
    return float(props.Mass())


def tessellate_normals(shp, tol, ang):
    """Siatka (wierzchołki, normalne, trójkąty) z normalnymi policzonymi z powierzchni CAD w każdym wierzchołku. Normalne uśredniane
    z trójkątów dają na dużych, łagodnych powierzchniach wachlarzowe cienie, bo triangulacja CAD ma tam długie, wąskie trójkąty.
    Wierzchołki są osobne dla każdej ściany B-rep, więc ostre krawędzie zostają ostre. Zwraca też liczbę normalnych zastępczych."""
    from OCP.BRep import BRep_Tool
    from OCP.BRepLib import BRepLib_ToolTriangulatedShape
    from OCP.TopAbs import TopAbs_REVERSED
    from OCP.TopLoc import TopLoc_Location
    shp.mesh(tol, ang)
    vs, ns, fs, off, fixed = [], [], [], 0, 0
    for f in shp.Faces():
        loc = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(f.wrapped, loc)
        if tri is None:
            continue
        BRepLib_ToolTriangulatedShape.ComputeNormals_s(f.wrapped, tri)
        T, nn, nt = loc.Transformation(), tri.NbNodes(), tri.NbTriangles()
        R = np.array([[T.Value(r, c) for c in range(1, 5)] for r in range(1, 4)])
        p = np.array([(q.X(), q.Y(), q.Z()) for q in (tri.Node(i) for i in range(1, nn + 1))]).reshape(-1, 3) @ R[:, :3].T + R[:, 3]
        n = np.array([(q.X(), q.Y(), q.Z()) for q in (tri.Normal(i) for i in range(1, nn + 1))]).reshape(-1, 3) @ R[:, :3].T
        t = np.array([tri.Triangle(i).Get() for i in range(1, nt + 1)], dtype=np.int64).reshape(-1, 3) - 1
        if f.wrapped.Orientation() == TopAbs_REVERSED:
            t, n = t[:, [0, 2, 1]], -n
        # kontrola względem trójkątów: normalna z punktu osobliwego albo odwrócona → średnia z trójkątów ważona polem
        g = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
        avg = np.zeros_like(p)
        for k in range(3):
            np.add.at(avg, t[:, k], g)
        ln = np.linalg.norm(avg, axis=1)
        avg = np.divide(avg, ln[:, None], out=np.zeros_like(avg), where=ln[:, None] > 1e-12)
        bad = (ln > 1e-12) & ((np.einsum("ij,ij->i", n, avg) < 0.5) | ~np.isfinite(n).all(axis=1) | (np.linalg.norm(n, axis=1) < 0.5))
        n[bad] = avg[bad]
        fixed += int(bad.sum())
        vs.append(p)
        ns.append(n)
        fs.append(t + off)
        off += nn
    n = np.vstack(ns)
    return np.vstack(vs), n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None], np.vstack(fs), fixed


def compress_glb(raw: bytes):
    """GLB → EXT_meshopt_compression (ENGINE/cad/glb_meshopt.mjs; skrypt sam dekoduje wynik i sprawdza błąd pozycji).
    Zwraca (bajty, opis kodowania). Bez Node.js – GLB nieskompresowany i ostrzeżenie."""
    node = shutil.which("node")
    if not node:
        print("UWAGA: brak Node.js – GLB zapisany bez kompresji (przeglądarka obsługuje oba warianty)", flush=True)
        return raw, {"encoding": "brak (Node.js niedostępny podczas budowania)", "raw_bytes": len(raw)}
    tmp_in, tmp_out = OUT / ".engine_raw.glb", OUT / ".engine_meshopt.glb"
    tmp_in.write_bytes(raw)
    try:
        r = subprocess.run([node, str(HERE / "glb_meshopt.mjs"), str(tmp_in), str(tmp_out)],
                           capture_output=True, text=True, check=False)
        if r.returncode != 0:
            sys.exit("Kompresja GLB nie powiodła się:\n" + r.stderr)
        info = json.loads(r.stdout)
        out = tmp_out.read_bytes()
    finally:
        for t in (tmp_in, tmp_out):
            t.unlink(missing_ok=True)
    info["raw_bytes"] = info.pop("in_bytes")
    info.pop("out_bytes", None)
    return out, info


def _mesh_one(key):
    t = time.time()
    shp = A.get_shape(key, _CACHE_DIR, reuse=True)
    bb = shp.BoundingBox()
    diag = math.sqrt(bb.xlen ** 2 + bb.ylen ** 2 + bb.zlen ** 2)
    tol, ang = tess_params(diag)
    # poprawność B-rep i eksport STEP – przed siatkowaniem (BRepMesh dopisuje do krawędzi wielokąty i potrafi zmienić
    # tolerancje, po czym BRepCheck zgłasza błąd dla bryły, która jako B-rep jest poprawna)
    valid, volume = bool(shp.isValid()), precise_volume(shp)
    if _STEP_DIR:
        cq.exporters.export(cq.Workplane().add(shp), str(Path(_STEP_DIR) / f"{key}.step"))
    vv, nn, ff, fixed = tessellate_normals(shp, tol, ang)
    return dict(key=key, verts=vv, normals=nn, normals_fixed=fixed, faces=ff, bbox=[bb.xlen, bb.ylen, bb.zlen], volume=volume,
                valid=valid, tol=tol, seconds=round(time.time() - t, 1))


def _init_worker(cache_dir, step_dir):
    global _CACHE_DIR, _STEP_DIR
    _CACHE_DIR, _STEP_DIR = cache_dir, step_dir
    A.build()


def mesh_all(keys, workers):
    if workers <= 1:
        return [_mesh_one(k) for k in keys]
    # 'spawn': procesy robocze nie dziedziczą stanu wątków OCC procesu głównego (z 'fork' bywa zawieszenie)
    with mp.get_context("spawn").Pool(workers, initializer=_init_worker, initargs=(_CACHE_DIR, _STEP_DIR)) as pool:
        return list(pool.imap_unordered(_mesh_one, keys))


# ----------------------------------------------------------------------------------------------
# Rekordy manifestu
# ----------------------------------------------------------------------------------------------
def part_records(meshes):
    recs, errors = {}, []
    for key, p in A.PARTS.items():
        m = meshes[key]
        bom = BOM_BY_PN.get(p["part_no"]) if p["part_no"] else None
        if bom and p["system"] and p["system"] != bom["system"]:
            errors.append(f"{key}: system {p['system']} ≠ system pozycji BOM {bom['system']}")
        if not bom and not p["system"]:
            errors.append(f"{key}: numer {p['part_no']!r} poza katalogiem i brak jawnego systemu")
        if p["material"] not in MAT:
            errors.append(f"{key}: nieznana klasa materiału {p['material']}")
        if not m["valid"]:
            errors.append(f"{key}: bryła niepoprawna (BRepCheck)")
        recs[key] = {
            "key": key,
            "name_pl": p["name_pl"],
            "name_en": p["name_en"],
            "function_pl": p["function_pl"],
            "function_status": "C",
            "function_source": FUNCTION_SOURCE,
            "part_no": p["part_no"],
            "bom_id": bom["id"] if bom else None,
            "bom_qty": bom["qty"] if bom else None,
            "bom_source": bom["source"] if bom else None,
            "bom_note": p["bom_note"],
            "system": bom["system"] if bom else p["system"],
            "system_source": "bom" if bom else "klasyfikacja projektu (brak pozycji w katalogu)",
            "material_class": p["material"],
            "material_status": p["material_status"],
            "material_source": p["material_source"],
            "qa_status": p["status"],
            "qa_reason": p["reason"],
            "params": p["params"],
            "bbox_mm": [round(c, 2) for c in m["bbox"]],
            "volume_mm3": round(m["volume"], 3),
            "triangles": int(len(m["faces"])),
            "tessellation_tol_mm": round(m["tol"], 3),
            "step": f"step/{key}.step",
        }
        if p.get("probe"):
            recs[key]["fastener_core_probe_mm"] = {"r": round(p["probe"][0], 3), "z0": p["probe"][1], "z1": p["probe"][2]}
    return recs, errors


def ordered_instances():
    """Kolejność: rodzic przed dzieckiem (wymóg hierarchii węzłów i przeglądarki)."""
    by = {i["id"]: i for i in A.INSTS}
    done, out = set(), []

    def add(i):
        if i["id"] in done:
            return
        if i["parent"]:
            add(by[i["parent"]])
        done.add(i["id"])
        out.append(i)

    for i in A.INSTS:
        add(i)
    return out


def instance_records(parts):
    recs, errors, counts = [], [], Counter()
    for i in ordered_instances():
        M = i["M"]
        R = M[:3, :3]
        if abs(np.linalg.det(R) - 1.0) > 1e-9 or not np.allclose(R.T @ R, np.eye(3), atol=1e-9):
            errors.append(f"{i['id']}: macierz nie jest obrotem sztywnym")
        eul = euler_zyx(R)
        rot = [clean(a, 6) for a in eul]
        pos = [clean(c, 4) for c in M[:3, 3]]
        err = np.abs(rot_from_euler(rot) - R).max()
        if err > 1e-6:
            errors.append(f"{i['id']}: rozkład na kąty Eulera – błąd {err:.2e}")
        bom_id = parts[i["part"]]["bom_id"]
        extra = dict(i["extra"])
        use = extra.pop("bom_use", None)
        if use:                                    # numer występuje w kilku pozycjach katalogu – wybór po opisie użycia
            pn = parts[i["part"]]["part_no"]
            hits = [it for it in engine_bom if pn in {q["no"] for q in it["part_numbers"]}
                    and use.lower() in f"{it['section']} | {it.get('name_en') or ''}".lower()]
            if len(hits) != 1:
                errors.append(f"{i['id']}: opis użycia {use!r} wskazuje {len(hits)} pozycji BOM z numerem {pn}")
            else:
                bom_id = hits[0]["id"]
        bom_inst = None
        if bom_id:
            counts[bom_id] += 1
            bom_inst = f"{bom_id}#{counts[bom_id]}"
        d = {"id": i["id"], "node": node_name(i["id"]), "bom_instance": bom_inst, "part": i["part"], "unit": i["unit"],
             "parent": i["parent"], "pos_mm": pos, "rot_deg": rot, "role": i["role"], "cyl": i["cyl"],
             "mates": i["mates"]}
        d.update(extra)
        if i["role"] == "spin" and "spin_ratio" not in d:
            errors.append(f"{i['id']}: rola spin bez spin_ratio")
        if i["role"] in ("valve", "tappet", "valve_spring") and "valve_kind" not in d:
            errors.append(f"{i['id']}: rola {i['role']} bez valve_kind")
        recs.append(d)
    return recs, errors


def kinematics():
    rb, rn, h = v("cam_base_r"), v("cam_nose_r"), v("valve_lift")
    return {
        "stroke_mm": E.STROKE, "crank_radius_mm": E.R, "conrod_length_mm": E.L, "compression_height_mm": E.CH,
        "deck_z_mm": E.DECK, "cam_axis_z_mm": E.CAM_Z, "head_z0_mm": E.HEAD_Z0, "valve_lift_mm": h,
        "crank_pin_phase_deg": v("crank_pin_phase_deg"), "firing_order": v("firing_order"),
        "inlet_peak_deg": v("inlet_peak_deg"), "exhaust_peak_deg": v("exhaust_peak_deg"),
        "event_duration_deg": v("event_duration_deg"), "cylinder_x_mm": E.XC, "valve_x_offset_mm": v("valve_x_offset"),
        "cam_base_r_mm": rb, "cam_nose_r_mm": rn,
        "event_duration_geom_deg": round(4.0 * math.degrees(math.acos((rb - rn) / (rb + h - rn))), 2),
        "lift_law": "popychacz płaski: h = max(0, (r_b + h_max − r_n)·cos((θ − θ_szczyt)/2) − (r_b − r_n))",
        "spring_installed_l_mm": E.SPRING_L,
        "roles": {
            "crank": "obrót wokół własnej osi X o θ",
            "cam": "obrót wokół własnej osi X o θ/2",
            "spin": "obrót wokół własnej osi X o θ·spin_ratio (rolki, koło pompy wtryskowej, wirnik zewnętrzny pompy oleju)",
            "piston": "z = r·cos(θ+φ) + √(L² − (r·sin(θ+φ))²)",
            "conrod": "y = −r·sin(θ+φ), z = r·cos(θ+φ), obrót X = −asin(r·sin(θ+φ)/L)",
            "valve": "z − wznios(θ)", "tappet": "z − wznios(θ)",
            "valve_spring": "skala Z = (L_mont − wznios(θ)) / L_mont (początek układu w gnieździe sprężyny)",
            "child": "ruch rodzica (węzeł potomny w GLB)", "static": "nieruchoma",
        },
        "status": "D (geometria) / B (skok) / C (fazy, kolejność zapłonu)",
    }


def interference_summary(src):
    f = OUT / "interference_report.json"
    if not f.exists():
        return {"status": "brak raportu – uruchom ENGINE/cad/check_interference.py"}
    r = json.loads(f.read_text(encoding="utf-8"))
    cur = r.get("source_sha256") == src
    return {"status": "aktualny" if cur else "NIEAKTUALNY (zmieniono źródła po kontroli)", "passed": bool(r.get("passed")) and cur,
            "static_collisions": len(r.get("static", {}).get("collisions", [])),
            "probe_failures": len(r.get("probe", {}).get("failures", [])),
            "moving_collisions": len(r.get("moving", {}).get("collisions", [])),
            "report": "interference_report.json"}


# ----------------------------------------------------------------------------------------------
def main():
    global _CACHE_DIR, _STEP_DIR
    ap = argparse.ArgumentParser()
    ap.add_argument("--step", action="store_true", help="zapisz też pliki STEP typów części (MODELS_3D/engine_l_series/step)")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--cache", default=str(HERE / ".brep_cache"))
    a = ap.parse_args()
    t0 = time.time()
    A.build()
    src = A.source_hash()
    log(f"złożenie: {len(A.PARTS)} typów, {len(A.INSTS)} instancji, {len(A.UNITS)} jednostek; źródła {src[:12]}")
    _CACHE_DIR = a.cache
    A.build_shapes(cache_dir=a.cache, workers=a.workers, log=log)
    OUT.mkdir(parents=True, exist_ok=True)
    if a.step:
        _STEP_DIR = str(OUT / "step")
        Path(_STEP_DIR).mkdir(parents=True, exist_ok=True)
        for f in Path(_STEP_DIR).glob("*.step"):
            if f.stem not in A.PARTS:
                f.unlink()                       # pliki typów usuniętych ze złożenia
    meshes = {m["key"]: m for m in mesh_all(list(A.PARTS), a.workers)}
    log(f"siatki: {sum(len(m['faces']) for m in meshes.values())} trójkątów w {len(meshes)} typach; normalne z powierzchni CAD: "
        f"{sum(len(m['verts']) for m in meshes.values())}, zastępcze: {sum(m['normals_fixed'] for m in meshes.values())} ({time.time() - t0:.0f} s)")

    parts, err_p = part_records(meshes)
    insts, err_i = instance_records(parts)
    if err_p or err_i:
        sys.exit("Błędy eksportu:\n  " + "\n  ".join(err_p + err_i))

    # --- GLB
    scene = trimesh.Scene()
    for key in A.PARTS:                        # kolejność rejestru (nie kolejność ukończenia procesów) → GLB powtarzalny
        m = meshes[key]
        mc = parts[key]["material_class"]
        rgba, metal, rough = MAT[mc]
        mesh = trimesh.Trimesh(vertices=m["verts"], faces=m["faces"], vertex_normals=m["normals"], process=False)
        mesh.visual = trimesh.visual.TextureVisuals(material=trimesh.visual.material.PBRMaterial(
            name=mc, baseColorFactor=linear_rgba(rgba), metallicFactor=metal, roughnessFactor=rough))
        scene.geometry[key] = mesh
    root = np.eye(4)
    root[:3, :3] *= 0.001                      # mm → m
    root = Z_UP_TO_Y_UP @ root                 # Z w górę → Y w górę (glTF)
    scene.graph.update(frame_from=scene.graph.base_frame, frame_to=ROOT_NODE, matrix=root)
    by = {i["id"]: i for i in A.INSTS}
    for d in insts:
        parent = node_name(d["parent"]) if d["parent"] else ROOT_NODE
        scene.graph.update(frame_from=parent, frame_to=d["node"], matrix=by[d["id"]]["M"], geometry=d["part"])
    glb, encoding = compress_glb(scene.export(file_type="glb", include_normals=True))
    (OUT / "engine_l_series.glb").write_bytes(glb)
    sha = hashlib.sha256(glb).hexdigest()

    tri_inst = sum(parts[d["part"]]["triangles"] for d in insts)
    manifest = {
        "schema": "fl-twin/engine-manifest/2",
        "engine": "L-Series 2.0 Di (20T2N) – Freelander I MY1999",
        "frame": json.load(open(HERE / "params_l_series.json", encoding="utf-8"))["frame"],
        "source_sha256": src,
        "glb": "engine_l_series.glb",
        "glb_sha256": sha,
        "glb_bytes": len(glb),
        "glb_encoding": encoding,
        "glb_root_node": ROOT_NODE,
        "glb_root_transform": "skala 0.001 (mm→m) i obrót Z-up→Y-up: (x, y, z)_silnik → (x, z, -y)_glTF",
        "instance_transform": "pos_mm, rot_deg – względem rodzica (parent) lub układu silnika; obrót R = Rz·Ry·Rx (three.js 'ZYX')",
        "kinematics": kinematics(),
        "pending_systems": [{"system": s, "note": n} for s, n in A.PENDING],
        "interference": interference_summary(src),
        "stats": {"part_types": len(parts), "instances": len(insts), "units": len(A.UNITS),
                  "triangles_types": sum(p["triangles"] for p in parts.values()), "triangles_instances": tri_inst,
                  "qa_part_types": dict(sorted(Counter(p["qa_status"] for p in parts.values()).items()))},
        "parts": parts,
        "instances": insts,
        "units": A.UNITS,
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    slow = sorted(meshes.values(), key=lambda m: -len(m["faces"]))[:8]
    log("najwięcej trójkątów: " + ", ".join(f"{m['key']} {len(m['faces'])}" for m in slow))
    log(f"typy: {len(parts)}, instancje: {len(insts)}, jednostki: {len(A.UNITS)}; GLB {len(glb) / 1e6:.2f} MB "
        f"(sha256 {sha[:12]}); trójkąty sceny {tri_inst}; {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
