"""
Druga, niezależna metoda kontroli części wspólnych: siatki trójkątów i biblioteka Manifold (Apache-2.0, pip install manifold3d).
Używana przez check_interference.py (etap `mesh`).

Powody:
  * działania OCCT na powierzchniach śrubowych bywają błędne (część wspólna śruby z gwintowanym otworem potrafi wyjść jako cała
    śruba albo zero), więc par śruba–część złączona nie da się wiarygodnie sprawdzić na bryłach B-rep;
  * wynik „0 kolizji” potwierdzony tylko jedną metodą jest słabszym dowodem niż wynik dwóch różnych metod.

Miara: objętość części wspólnej V i jej średnia grubość 2V/A (A – pole powierzchni). Powierzchnie walcowe stykające się bez luzu
dają na siatkach pozorną część wspólną o grubości rzędu odchyłki cięciwy (TOL = 0,02 mm); liczy się dopiero V > V_MIN i grubość > T_NOISE.
"""
from __future__ import annotations

import multiprocessing as mp
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

TOL, ANG = 0.02, 0.2                # odchyłka cięciwy [mm] i kąt [rad] siatek kontrolnych
V_MIN, T_NOISE = 0.5, 0.12          # progi: objętość [mm³] i średnia grubość [mm]
HEAD_GAP = 0.03                     # mm – łeb badany od tej wysokości nad przylgą (sam styk nie jest kolizją)
WELD = 1e-5                         # mm – sklejanie wierzchołków wspólnych krawędzi

_MAN: dict[str, object] = {}
_DIR: Path | None = None


# ----------------------------------------------------------------------------------------------
# Siatki
# ----------------------------------------------------------------------------------------------
def _weld(v, f):
    q = np.round(v / WELD).astype(np.int64)
    _, idx, inv = np.unique(q, axis=0, return_index=True, return_inverse=True)
    f = inv.reshape(-1)[f]
    ok = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])
    return v[idx], f[ok]


def _close(f):
    """Uzupełnia brakujące trójkąty-drzazgi (OCCT pomija czasem trójkąt o zerowej prawie wysokości). Zwraca (ściany, liczba dodanych)."""
    c = Counter(map(tuple, np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]).tolist()))
    nxt = defaultdict(list)
    for (a, b), n in c.items():
        for _ in range(n - c.get((b, a), 0)):
            nxt[b].append(a)                                   # brakująca półkrawędź b → a
    add = []
    while nxt:
        start = next(iter(nxt))
        loop, cur = [start], start
        while True:
            if cur not in nxt:
                return f, -1                                   # pętla otwarta – siatki nie da się domknąć
            b = nxt[cur].pop()
            if not nxt[cur]:
                del nxt[cur]
            if b == start:
                break
            loop.append(b)
            cur = b
        add += [(loop[0], loop[i], loop[i + 1]) for i in range(1, len(loop) - 1)]
    return (np.vstack([f, np.array(add, dtype=f.dtype)]) if add else f), len(add)


def _manifold(v, f):
    import manifold3d as m
    return m.Manifold(m.Mesh64(vert_properties=v, tri_verts=f.astype(np.uint64)))


def mesh_one(job):
    """(klucz, bryła) → plik .npz; zwraca (klucz, trójkąty, dodane, objętość siatki, objętość B-rep, błąd)."""
    key, shape = job
    vv, tt = shape.tessellate(TOL, ANG)
    v = np.array([(p.x, p.y, p.z) for p in vv])
    v, f = _weld(v, np.array(tt, dtype=np.int64).reshape(-1, 3))
    added, err, vol = 0, None, 0.0
    try:
        m = _manifold(v, f)
    except Exception:                                          # noqa: BLE001 – siatka otwarta: spróbuj domknąć
        f, added = _close(f)
        try:
            m = _manifold(v, f)
        except Exception as e:                                 # noqa: BLE001
            m, err = None, repr(e)[:120]
    if m is not None:
        vol = m.volume()
        np.savez(_DIR / f"{key}.npz", v=v, f=f)
    return key, len(f), added, vol, shape.Volume(), err


def man(key):
    if key not in _MAN:
        z = np.load(_DIR / f"{key}.npz")
        _MAN[key] = _manifold(z["v"], z["f"])
    return _MAN[key]


# ----------------------------------------------------------------------------------------------
# Pary
# ----------------------------------------------------------------------------------------------
def _measure(c, M):
    V = float(c.volume())
    if V <= 0.0:
        return 0.0, 0.0, None
    t = float(2.0 * V / c.surface_area())
    box = None
    if V > V_MIN:
        b = np.array(c.bounding_box()).reshape(2, 3)
        q = np.array([[x, y, z, 1.0] for x in b[:, 0] for y in b[:, 1] for z in b[:, 2]]) @ M.T
        box = [round(float(w), 2) for w in (*q[:, :3].min(axis=0), *q[:, :3].max(axis=0))]
    return V, t, box


def pair(job):
    """job = (znacznik, a, klucz_a, M_a, b, klucz_b, M_b, z_łba). z_łba – dla złącza `a`: wysokość przylgi łba w układzie złącza;
    wtedy osobno liczony jest łeb (nad przylgą) i trzpień z gwintem (pod przylgą)."""
    tag, a, ka, Ma, b, kb, Mb, zh = job
    try:
        T = (np.linalg.inv(Ma) @ Mb)[:3, :4]
        ma, mb = man(ka), man(kb).transform(T)
        if zh is None:
            return tag, a, b, _measure(ma ^ mb, Ma), None, None
        head = ma.trim_by_plane((0.0, 0.0, 1.0), zh + HEAD_GAP)
        shank = ma.trim_by_plane((0.0, 0.0, -1.0), -zh)
        h = _measure(head ^ mb, Ma) if not head.is_empty() else (0.0, 0.0, None)
        return tag, a, b, _measure(shank ^ mb, Ma), h, None
    except Exception as e:                                     # noqa: BLE001
        return tag, a, b, None, None, repr(e)[:200]


def significant(m):
    return bool(m and m[0] > V_MIN and m[1] > T_NOISE)


# ----------------------------------------------------------------------------------------------
# Procesy
# ----------------------------------------------------------------------------------------------
def _init(d, cad_dir, cache_dir):
    global _DIR
    _DIR = Path(d)
    sys.path.insert(0, cad_dir)
    import check_interference as Q
    Q._init_worker(cache_dir)


def _mesh_job(key):
    """Klucz typu części albo „valve_spring@długość”."""
    import check_interference as Q
    shp = Q.spring_shape(float(key.split("@")[1])) if "@" in key else Q.shape(key)
    return mesh_one((key, shp))


HEAVY = {"cyl_block": 0, "cyl_head": 1, "crankshaft": 2, "cam_carrier": 3, "camshaft": 4, "injection_pump": 5}


def run(keys, jobs, tmp_dir, cache_dir, workers=4):
    """Siatki wszystkich kluczy i części wspólne wszystkich par. Zwraca (lista siatek, lista wyników, czas siatek)."""
    cad = str(Path(__file__).resolve().parent)
    t = time.time()
    with mp.get_context("spawn").Pool(workers, initializer=_init, initargs=(str(tmp_dir), cad, cache_dir)) as pool:
        meshes = list(pool.imap_unordered(_mesh_job, sorted(keys, key=lambda k: HEAVY.get(k, 9))))
        t_mesh = time.time() - t
        bad = {m[0] for m in meshes if m[5]}
        todo = sorted((j for j in jobs if j[2] not in bad and j[5] not in bad), key=lambda j: min(HEAVY.get(j[2], 9), HEAVY.get(j[5], 9)))
        res = list(pool.imap_unordered(pair, todo, chunksize=8))
    return meshes, res, t_mesh
