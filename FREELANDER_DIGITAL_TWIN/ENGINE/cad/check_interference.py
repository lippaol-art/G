#!/usr/bin/env python3
"""
Kontrola kolizji złożenia silnika L-Series (assembly.py) → raport JSON (MODELS_3D/engine_l_series/interference_report.json).

Etapy:
  static  – wszystkie pary instancji w położeniu wału θ = 0 (zawory i popychacze wg krzywek, sprężyny ściśnięte o wznios);
  probe   – rdzeń trzpienia każdej śruby / szpilki / korka (walec ⌀0,8·d) musi leżeć w otworach: wykrywa śruby dłuższe
            niż gwint otworu, otwory przesunięte względem śrub i śruby przechodzące przez inne części;
  moving  – części ruchome w kątach wału 0…690° co 30° (wał, tłoki, korbowody i rolki – 0…330°) oraz zawory przy GMP
            przepłukania każdego cylindra (−15…+15°) względem tłoków;
  walls   – minimalne grubości ścianek: (1) wewnątrz głowicy między wnękami (kanały, gniazda zaworów, gniazda popychaczy,
            prowadnice, otwory wtryskiwaczy, świec i śrub) – bryły narzędzi przycięte do głowicy; (2) w bloku między
            płaszczem wodnym a cylindrami, gwintami, kanałami oleju, gniazdami i powierzchnią zewnętrzną;
            błąd < WALL_MIN, ostrzeżenie < WALL_WARN.
Pary zadeklarowane w `mates` (gwint, wcisk, styk zamierzony, pasek–koło) nie są liczone jako kolizje w etapach static
i moving; etap probe sprawdza rdzenie złączy względem WSZYSTKICH części.
Progi: część wspólna > 0,5 mm³ (static, moving), > 0,05 mm³ (probe).

Uruchomienie:
  python ENGINE/cad/check_interference.py [--cache KATALOG] [--reuse] [--rebuild k1,k2] [--stages static,probe,moving,walls]
                                          [--workers 4] [--report PLIK]
Raport jest ważny tylko dla źródeł o skrócie `source_sha256` (test projektu porównuje go z bieżącymi plikami).
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
import multiprocessing as mp
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import cadquery as cq
import numpy as np
from OCP.gp import gp_Trsf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import assembly as A          # noqa: E402
import engine_layout as E     # noqa: E402
import parts_core as C        # noqa: E402
import parts_head as H        # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_REPORT = ROOT / "MODELS_3D/engine_l_series/interference_report.json"
TOL_VOL = 0.5
TOL_PROBE = 0.05
WALL_MIN, WALL_WARN = 1.5, 2.5     # mm – minimalna / ostrzegawcza grubość ścianki między wnękami głowicy i bloku (D)

SHAPES: dict[str, cq.Shape] = {}
LBOX: dict[str, np.ndarray] = {}           # 8 narożników prostopadłościanu otaczającego (układ lokalny)
SPRINGS: dict[float, cq.Shape] = {}
CACHE_DIR = None
SRC = A.source_hash()


def log(*a):
    print(*a, flush=True)


def loc(M):
    t = gp_Trsf()
    t.SetValues(*[float(M[r, c]) for r in range(3) for c in range(4)])
    return cq.Location(t)


def corners(bb):
    return np.array([[x, y, z, 1.0] for x in (bb.xmin, bb.xmax) for y in (bb.ymin, bb.ymax) for z in (bb.zmin, bb.zmax)])


def wbox(key, M):
    c = (M @ LBOX[key].T).T[:, :3]
    return c.min(axis=0), c.max(axis=0)


def boxes_overlap(a, b, tol=0.01):
    return bool(np.all(a[0] < b[1] - tol) and np.all(b[0] < a[1] - tol))


# ----------------------------------------------------------------------------------------------
# Sprężyny zaworów ściśnięte o wznios (długość zaokrąglona w dół do 0,25 mm – wierzch sprężyny nigdy nad talerzykiem)
# ----------------------------------------------------------------------------------------------
def shape(key):
    """Bryła typu części (w procesie roboczym wczytywana z pamięci podręcznej BREP przy pierwszym użyciu)."""
    if key not in SHAPES:
        SHAPES[key] = A.get_shape(key, CACHE_DIR, reuse=True)
    return SHAPES[key]


def _init_worker(cache_dir):
    global CACHE_DIR
    CACHE_DIR = cache_dir
    A.build()


def spring_len(lift):
    return math.floor((E.SPRING_L - lift) / 0.25 + 1e-9) * 0.25


def spring_shape(length):
    if length not in SPRINGS:
        if abs(length - E.SPRING_L) < 1e-9:
            SPRINGS[length] = shape("valve_spring")
        else:
            f = Path(CACHE_DIR) / f"_valve_spring_{length:.2f}_{SRC[:12]}.brep"
            if f.exists():
                SPRINGS[length] = cq.Shape.importBrep(str(f))
            else:
                SPRINGS[length] = H.valve_spring(length)
                tmp = f.with_suffix(f".{mp.current_process().pid}.tmp")
                SPRINGS[length].exportBrep(str(tmp))
                tmp.replace(f)
    return SPRINGS[length]


# ----------------------------------------------------------------------------------------------
# Grupy sztywne i konfiguracje
# ----------------------------------------------------------------------------------------------
def groups():
    by = {i["id"]: i for i in A.INSTS}
    g = {}
    for i in A.INSTS:
        r = i
        while r["parent"]:
            r = by[r["parent"]]
        if i["role"] == "valve_spring":
            g[i["id"]] = "SPRING:" + i["id"]
        elif r["role"] in ("crank", "cam", "piston", "conrod", "valve", "tappet", "spin"):
            g[i["id"]] = r["id"]
        else:
            g[i["id"]] = "STATIC"
    return g


def lifts(theta):
    out = {}
    for i in A.INSTS:
        if i["role"] in ("valve", "tappet", "valve_spring"):
            out[i["id"]] = A.valve_lift(i["extra"]["valve_kind"], i["cyl"], theta)
    return out


def same_valve_skip(a, b):
    """Sprężyna – własny zawór (z talerzykiem i klinami) i własny popychacz: styk z założenia (pomijane)."""
    for x, y in ((a, b), (b, a)):
        if x.startswith("ENG.SPRING."):
            tag = x[len("ENG.SPRING."):]
            if y == f"ENG.VALVE.{tag}" or y.startswith(f"ENG.VALVE.{tag}.") or y == f"ENG.TAPPET.{tag}":
                return True
    return False


# ----------------------------------------------------------------------------------------------
# Obliczenia (procesy potomne dziedziczą SHAPES przez fork)
# ----------------------------------------------------------------------------------------------
def _intersect(job):
    tag, ia, ka, Ma, ib, kb, Mb, la, lb = job
    try:
        sa = (spring_shape(la) if ka == "valve_spring" else shape(ka)).moved(loc(Ma))
        sb = (spring_shape(lb) if kb == "valve_spring" else shape(kb)).moved(loc(Mb))
        common = sa.intersect(sb)
        vol = common.Volume()
        if vol > (TOL_PROBE if tag.startswith("probe") else TOL_VOL):
            bb = common.BoundingBox()
            box = [round(q, 2) for q in (bb.xmin, bb.ymin, bb.zmin, bb.xmax, bb.ymax, bb.zmax)]
        else:
            box = None
        return tag, ia, ib, float(vol), box, None
    except Exception as e:                       # noqa: BLE001
        return tag, ia, ib, None, None, repr(e)[:200]


def _probe_shape(key):
    r, z0, z1 = A.PARTS[key]["probe"]
    return cq.Solid.makeCylinder(r, z1 - z0, cq.Vector(0, 0, z0), cq.Vector(0, 0, 1))


def _probe(job):
    tag, ia, ka, Ma, ib, kb, Mb, la, lb = job
    try:
        sa = _probe_shape(ka).moved(loc(Ma))
        sb = (spring_shape(lb) if kb == "valve_spring" else shape(kb)).moved(loc(Mb))
        common = sa.intersect(sb)
        vol = common.Volume()
        box = None
        if vol > TOL_PROBE:
            bb = common.BoundingBox()
            box = [round(q, 2) for q in (bb.xmin, bb.ymin, bb.zmin, bb.xmax, bb.ymax, bb.zmax)]
        return tag, ia, ib, float(vol), box, None
    except Exception as e:                       # noqa: BLE001
        return tag, ia, ib, None, None, repr(e)[:200]


def run_jobs(fn, jobs, workers):
    """Procesy 'spawn' (nie 'fork'): po wczytaniu brył OCC w procesie głównym procesy potomne z 'fork' potrafią
    zawisnąć na odziedziczonym stanie wątków OCC – każdy proces roboczy wczytuje więc bryły sam (BREP)."""
    if not jobs:
        return []
    if workers <= 1:
        return [fn(j) for j in jobs]
    # zadania z dużymi bryłami najpierw – lepsze rozłożenie obciążenia
    heavy = {"cyl_block": 0, "cyl_head": 1, "crankshaft": 2, "cam_carrier": 3, "camshaft": 4, "oil_pump_housing": 5}
    jobs = sorted(jobs, key=lambda j: min(heavy.get(j[2], 9), heavy.get(j[5], 9)))
    with mp.get_context("spawn").Pool(workers, initializer=_init_worker, initargs=(CACHE_DIR,)) as pool:
        return list(pool.imap_unordered(fn, jobs, chunksize=2))


SEEN: dict[tuple, tuple] = {}              # położenie względne pary → (objętość części wspólnej, błąd); wspólne dla etapów


def pose_key(job):
    """Para kształtów i położenie względne M_a⁻¹·M_b – tylko od nich (i od długości sprężyn) zależy część wspólna."""
    _, _, ka, Ma, _, kb, Mb, la, lb = job
    if ka > kb:
        ka, Ma, la, kb, Mb, lb = kb, Mb, lb, ka, Ma, la
    return ka, kb, la, lb, (np.round(np.linalg.inv(Ma) @ Mb, 6) + 0.0).tobytes()


def run_pairs(jobs, workers):
    """Części wspólne wszystkich par; to samo położenie względne (zamknięty zawór w prowadnicy, tłok z korbowodem w cylindrach
    1 i 4) liczone raz. Pary z kolizją lub błędem są liczone każda osobno, żeby raport podał właściwe miejsce.
    Zwraca (wyniki dla każdej pary, liczba policzonych położeń)."""
    keys = [pose_key(j) for j in jobs]
    new = {}
    for j, k in zip(jobs, keys):
        if k not in SEEN:
            new.setdefault(k, j)
    res = {r[:3]: r for r in run_jobs(_intersect, list(new.values()), workers)}
    for k, j in new.items():
        r = res[(j[0], j[1], j[4])]
        SEEN[k] = (r[3], r[5])
    bad = [j for j, k in zip(jobs, keys) if SEEN[k][1] or SEEN[k][0] > TOL_VOL]
    out = [(j[0], j[1], j[4], SEEN[k][0], None, None) for j, k in zip(jobs, keys) if not (SEEN[k][1] or SEEN[k][0] > TOL_VOL)]
    return out + run_jobs(_intersect, bad, workers), len(new)


# ----------------------------------------------------------------------------------------------
def main():
    global CACHE_DIR, SRC
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default=str(Path(__file__).resolve().parent / ".brep_cache"))
    ap.add_argument("--reuse", action="store_true", help="przyjmij istniejące pliki BREP bez sprawdzania skrótu (iteracje)")
    ap.add_argument("--rebuild", default="", help="klucze typów do przebudowy (po przecinku)")
    ap.add_argument("--stages", default="static,probe,moving,walls")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--report", default=str(DEFAULT_REPORT))
    a = ap.parse_args()
    CACHE_DIR = a.cache
    stages = set(a.stages.split(","))
    t0 = time.time()
    A.build()
    src = SRC = A.source_hash()
    log(f"typy części: {len(A.PARTS)}, instancje: {len(A.INSTS)}, jednostki: {len(A.UNITS)}; źródła {src[:12]}")
    rebuild = tuple(k for k in a.rebuild.split(",") if k)
    info = A.build_shapes(cache_dir=a.cache, reuse=a.reuse, rebuild=rebuild, workers=a.workers, log=log)
    invalid = sorted(k for k, (dt, ok, vol) in info.items() if not ok)
    for k in A.PARTS:
        LBOX[k] = corners(shape(k).BoundingBox())
    log(f"bryły: {len(SHAPES)} ({time.time() - t0:.0f} s); niepoprawne: {invalid}")

    grp = groups()
    mates = {frozenset((i["id"], m)) for i in A.INSTS for m in i["mates"]}
    by = {i["id"]: i for i in A.INSTS}
    ids = [i["id"] for i in A.INSTS]
    report = {"schema": "fl-twin/interference-report/1", "source_sha256": src,
              "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "counts": {"part_types": len(A.PARTS), "instances": len(A.INSTS)}, "invalid_shapes": invalid,
              "thresholds_mm3": {"static_moving": TOL_VOL, "probe": TOL_PROBE}, "wall_thresholds_mm": [WALL_MIN, WALL_WARN]}
    # sprężyny – długość zblokowana a najmniejsza długość pracy
    lmin = E.SPRING_L - E.v("valve_lift")
    report["valve_spring"] = {"installed_l_mm": E.SPRING_L, "min_working_l_mm": lmin, "solid_l_mm": H.spring_solid_length(),
                              "coil_bind_margin_mm": round(lmin - H.spring_solid_length(), 3),
                              "ok": lmin > H.spring_solid_length() + 0.5}

    def wmats(theta):
        return A.world_matrices(theta)

    # ---------------- static
    if "static" in stages:
        t = time.time()
        Mw = wmats(0.0)
        lf = lifts(0.0)
        wb = {}
        for iid in ids:
            k = by[iid]["part"]
            Ms = Mw[iid]
            if k == "valve_spring":
                ln = spring_len(lf[iid])
                c = (Ms @ corners(spring_shape(ln).BoundingBox()).T).T[:, :3]
                wb[iid] = (c.min(axis=0), c.max(axis=0))
            else:
                wb[iid] = wbox(k, Ms)
        jobs, skipped = [], 0
        for ia, ib in itertools.combinations(ids, 2):
            if not boxes_overlap(wb[ia], wb[ib]):
                continue
            if frozenset((ia, ib)) in mates or same_valve_skip(ia, ib):
                skipped += 1
                continue
            ka, kb = by[ia]["part"], by[ib]["part"]
            jobs.append(("static", ia, ka, Mw[ia], ib, kb, Mw[ib],
                         spring_len(lf[ia]) if ka == "valve_spring" else None,
                         spring_len(lf[ib]) if kb == "valve_spring" else None))
        log(f"static: {len(jobs)} par do sprawdzenia (pominięte złącza: {skipped})")
        res, n_poses = run_pairs(jobs, a.workers)
        col = sorted([dict(a=r[1], b=r[2], vol_mm3=round(r[3], 2), box=r[4]) for r in res if r[3] is not None and r[3] > TOL_VOL],
                     key=lambda d: -d["vol_mm3"])
        err = [dict(a=r[1], b=r[2], error=r[5]) for r in res if r[5]]
        report["static"] = {"theta_deg": 0.0, "pairs_tested": len(jobs), "relative_poses_computed": n_poses, "pairs_skipped_mates": skipped,
                            "collisions": col, "errors": err, "seconds": round(time.time() - t)}
        log(f"static: {len(col)} kolizji, {len(err)} błędów ({time.time() - t:.0f} s)")
        for c in col[:60]:
            log(f"  KOLIZJA {c['a']} × {c['b']}: {c['vol_mm3']} mm³ {c['box']}")
        for e in err[:20]:
            log(f"  BŁĄD {e['a']} × {e['b']}: {e['error']}")

    # ---------------- probe
    if "probe" in stages:
        t = time.time()
        Mw = wmats(0.0)
        lf = lifts(0.0)
        jobs = []
        n_probe = 0
        for ia in ids:
            ka = by[ia]["part"]
            if not A.PARTS[ka].get("probe"):
                continue
            n_probe += 1
            pr = _probe_shape(ka)
            c = (Mw[ia] @ corners(pr.BoundingBox()).T).T[:, :3]
            pbox = (c.min(axis=0), c.max(axis=0))
            for ib in ids:
                if ib == ia:
                    continue
                kb = by[ib]["part"]
                if kb == "valve_spring":
                    continue
                if not boxes_overlap(pbox, wbox(kb, Mw[ib])):
                    continue
                jobs.append(("probe", ia, ka, Mw[ia], ib, kb, Mw[ib], None, None))
        log(f"probe: {n_probe} złączy, {len(jobs)} par")
        res = run_jobs(_probe, jobs, a.workers)
        fail = sorted([dict(fastener=r[1], other=r[2], vol_mm3=round(r[3], 3), box=r[4]) for r in res
                       if r[3] is not None and r[3] > TOL_PROBE], key=lambda d: -d["vol_mm3"])
        err = [dict(a=r[1], b=r[2], error=r[5]) for r in res if r[5]]
        report["probe"] = {"fasteners": n_probe, "pairs_tested": len(jobs), "failures": fail, "errors": err,
                           "seconds": round(time.time() - t)}
        log(f"probe: {len(fail)} niezgodności, {len(err)} błędów ({time.time() - t:.0f} s)")
        for f in fail[:60]:
            log(f"  RDZEŃ {f['fastener']} w {f['other']}: {f['vol_mm3']} mm³ {f['box']}")

    # ---------------- moving
    if "moving" in stages:
        t = time.time()
        moving_groups = sorted({g for g in grp.values() if g != "STATIC" and not g.startswith("SPRING:")})
        order = {g: k for k, g in enumerate(moving_groups)}
        crank_like = {g for g in moving_groups if by[g]["role"] in ("crank", "piston", "conrod", "spin")}
        cam_like = {g for g in moving_groups if by[g]["role"] in ("cam", "valve", "tappet")}
        members = {g: [i for i in ids if grp[i] == g] for g in moving_groups}
        configs = []
        for th in range(0, 720, 30):
            act = set(cam_like) | (set(crank_like) if th < 360 else set())
            configs.append((float(th), act, None))
        fo = E.v("firing_order")
        for c in (1, 2, 3, 4):
            ov = (180.0 * fo.index(c) + 360.0) % 720.0
            vg = {g for g in cam_like if by[g]["role"] == "valve" and by[g]["cyl"] == c}
            for off in (-15.0, -10.0, -7.0, -4.0, 0.0, 4.0, 7.0, 10.0, 15.0):
                configs.append(((ov + off) % 720.0, vg, f"ENG.PISTON.{c}"))
        jobs = []
        for th, act, only in configs:
            Mw = wmats(th)
            lf = lifts(th)
            wbt = {}

            def wbx(iid):
                if iid not in wbt:
                    k = by[iid]["part"]
                    if k == "valve_spring":
                        c_ = (Mw[iid] @ corners(spring_shape(spring_len(lf[iid])).BoundingBox()).T).T[:, :3]
                        wbt[iid] = (c_.min(axis=0), c_.max(axis=0))
                    else:
                        wbt[iid] = wbox(k, Mw[iid])
                return wbt[iid]

            for g in sorted(act, key=order.get):
                for ia in members[g]:
                    for ib in ids:
                        gb = grp[ib]
                        if gb == g:
                            continue
                        if only and not (ib == only or ib.startswith(only + ".")):
                            continue
                        if gb in act and order[gb] < order[g]:
                            continue                           # para sprawdzona od strony drugiej grupy
                        if frozenset((ia, ib)) in mates or same_valve_skip(ia, ib):
                            continue
                        if not boxes_overlap(wbx(ia), wbx(ib)):
                            continue
                        ka, kb = by[ia]["part"], by[ib]["part"]
                        jobs.append((f"moving@{th:g}", ia, ka, Mw[ia], ib, kb, Mw[ib], None,
                                     spring_len(lf[ib]) if kb == "valve_spring" else None))
        # wstępna budowa potrzebnych sprężyn (w procesie głównym – dziedziczone przez fork)
        for j in jobs:
            if j[5] == "valve_spring":
                spring_shape(j[8])
        log(f"moving: {len(configs)} konfiguracji, {len(jobs)} par")
        res, n_poses = run_pairs(jobs, a.workers)
        col = sorted([dict(theta=r[0].split("@")[1], a=r[1], b=r[2], vol_mm3=round(r[3], 2), box=r[4]) for r in res
                      if r[3] is not None and r[3] > TOL_VOL], key=lambda d: (-d["vol_mm3"]))
        err = [dict(theta=r[0].split("@")[1], a=r[1], b=r[2], error=r[5]) for r in res if r[5]]
        report["moving"] = {"configurations": [dict(theta_deg=c[0], active_groups=len(c[1]), only=c[2]) for c in configs],
                            "pairs_tested": len(jobs), "relative_poses_computed": n_poses, "collisions": col, "errors": err,
                            "seconds": round(time.time() - t)}
        log(f"moving: {len(col)} kolizji, {len(err)} błędów; położeń policzonych: {n_poses} ({time.time() - t:.0f} s)")
        for c in col[:60]:
            log(f"  KOLIZJA θ={c['theta']} {c['a']} × {c['b']}: {c['vol_mm3']} mm³ {c['box']}")

    # ---------------- walls (ścianki głowicy i bloku)
    if "walls" in stages:
        t = time.time()
        clip = cq.Solid.makeBox(E.BLOCK_X1 - E.BLOCK_X0 + 100, 400, E.CAM_Z + 200 - E.HEAD_Z0,
                                cq.Vector(E.BLOCK_X0 - 50, -200, E.HEAD_Z0))
        tools = {k: v.intersect(clip) for k, v in H.head_cavity_tools().items()}
        rows = []

        def _row(group, ka, kb, d):
            return dict(group=group, a=ka, b=kb, wall_mm=round(d, 3),
                        status="BŁĄD" if d < WALL_MIN else ("UWAGA" if d < WALL_WARN else "OK"))

        for ka, kb in H.head_wall_pairs():
            rows.append(_row("głowica", ka, kb, tools[ka].distance(tools[kb])))
        btools = C.block_wall_tools()
        for ka, kb in C.block_wall_pairs():
            rows.append(_row("blok", ka, kb, btools[ka].distance(btools[kb])))
        rows.sort(key=lambda r_: r_["wall_mm"])
        report["walls"] = {"min_mm": WALL_MIN, "warn_mm": WALL_WARN, "pairs_tested": len(rows),
                           "failures": [r_ for r_ in rows if r_["status"] == "BŁĄD"],
                           "warnings": [r_ for r_ in rows if r_["status"] == "UWAGA"],
                           "thinnest": rows[:12],
                           "thinnest_block": [r_ for r_ in rows if r_["group"] == "blok"][:8],
                           "seconds": round(time.time() - t),
                           "note": "Głowica: płaszcz wodny niezamodelowany – ścianki do płaszcza głowicy nie są sprawdzane. Blok: "
                                   "płaszcz wodny (D) względem cylindrów, gwintów, kanałów oleju, gniazd i obrysu zewnętrznego "
                                   "bez nadlewów (zachowawczo); gniazda zaślepek rdzeni i otwory wodne płyty połączone z "
                                   "płaszczem celowo – pominięte."}
        log(f"walls: {len(rows)} par, najcieńsza {rows[0]['wall_mm']} mm ({rows[0]['a']} – {rows[0]['b']}); "
            f"błędy {len(report['walls']['failures'])}, ostrzeżenia {len(report['walls']['warnings'])} ({time.time() - t:.0f} s)")

    report["stages"] = sorted(stages)
    report["seconds_total"] = round(time.time() - t0)
    ok = (not invalid and report["valve_spring"]["ok"]
          and all(not report.get(s_, {}).get(k_) for s_, k_ in (("static", "collisions"), ("static", "errors"),
                                                                ("probe", "failures"), ("probe", "errors"),
                                                                ("moving", "collisions"), ("moving", "errors"),
                                                                ("walls", "failures"))))
    report["passed"] = bool(ok and stages >= {"static", "probe", "moving", "walls"} and not a.reuse)
    report["note"] = ("Kontrola geometryczna modelu rekonstrukcyjnego (wymiary w większości status D) – brak kolizji oznacza "
                      "spójność modelu, nie zgodność z rysunkami producenta.")
    Path(a.report).parent.mkdir(parents=True, exist_ok=True)
    Path(a.report).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    log(f"raport: {a.report}; wynik: {'OK' if ok else 'BŁĘDY'} ({time.time() - t0:.0f} s)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
