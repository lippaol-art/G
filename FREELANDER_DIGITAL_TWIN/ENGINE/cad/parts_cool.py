"""
Układ chłodzenia – części silnika (D, chyba że zaznaczono inaczej).

Króciec wylotu cieczy PEQ100710L z uszczelką PES100130L i 4 śrubami FS108207L (M8×20, dekoder numeru – C) na podkładce
głowicy (E.WOUTLET_POS, strona +Y, tył). Kształt wg zdjęcia sprzedawcy części (kołnierz z 4 otworami w narożach i
uszczelką profilową wokół kanału, korpus skrzynkowy, boczny króciec węża, 3 nadlewy gwintowane na górze) – proporcje
odczytane ze zdjęcia, wymiary D. Kierunek króćca węża (−X, wzdłuż głowicy) – ZAŁOŻENIE.

Bryły budowane od razu w układzie silnika (instancja w punkcie 0): X – oś wału (+X koło zamachowe), Z – w górę,
+Y – strona dolotu.
"""
from __future__ import annotations

import cadquery as cq

import cadlib as L
import engine_layout as E

Vec = cq.Vector

WO_X, _WO_Y, WO_Z = E.WOUTLET_POS
WO_FACE = E.HW + 2.0                 # przylga podkładki głowicy (y)
WO_FLANGE_T = 9.0
WO_FLANGE = (54.0, 56.0, 9.0)        # szerokość (x), wysokość (z), promień naroży
WO_BODY = (32.0, 32.0, 12.0)         # przekrój korpusu (x, z, r): naroża omijają łby M8 (⌀17,9) o 1,7 mm
WO_BODY_DEPTH = 40.0                 # korpus od tylnej powierzchni kołnierza wzdłuż +Y
WO_PORT = (26.0, 26.0, 9.0)          # kanał wewnętrzny (ścianka 3 mm)
WO_SPIGOT = (34.0, 28.0, 38.0)       # króciec węża: ⌀ zewn., ⌀ wewn., wysięg od ściany korpusu
WO_BEAD = (37.0, 3.0, 6.0)           # zgrubienie zabezpieczające wąż: ⌀, szerokość, odległość od końca
WO_BOSS_Y = (113.0, 126.0, 139.0)    # 3 nadlewy gwintowane na górze korpusu (położenie wzdłuż y) – liczba wg zdjęcia
WO_BOSS = (11.0, 8.0)                # ⌀ i wysokość nadlewu ponad korpus
WO_GROOVE = (36.0, 36.0, 13.0, 2.4, 1.6)   # rowek uszczelki: oś rowka (x, z, r), szerokość, głębokość


def _y_mid():
    return WO_FACE + WO_FLANGE_T + WO_BODY_DEPTH / 2.0


def outlet_elbow():
    """PEQ100710L – króciec (kolano) wylotu cieczy z głowicy, odlew aluminiowy."""
    fx, fz, fr = WO_FLANGE
    y0, y1 = WO_FACE, WO_FACE + WO_FLANGE_T
    flange = L.xz_prism(L.rect(WO_X, WO_Z, fx, fz, fr), y0, y1)
    bx, bz, br = WO_BODY
    y2 = y1 + WO_BODY_DEPTH
    body = L.xz_prism(L.rect(WO_X, WO_Z, bx, bz, br), y1 - 1.0, y2)
    body = L.try_fillet(body, ">Y", 5.0)
    so, si, sl = WO_SPIGOT
    ym = _y_mid()
    xs0 = WO_X - bx / 2.0 + 2.0
    spig = L.cyl("X", so, sl + 2.0, (xs0 - sl - 2.0, ym, WO_Z))
    bd, bw, boff = WO_BEAD
    bead = L.cyl("X", bd, bw, (xs0 - sl + boff - bw, ym, WO_Z))
    bosses = [L.cyl("Z", WO_BOSS[0], WO_BOSS[1] + 3.0, (WO_X, y, WO_Z + bz / 2.0 - 3.0)) for y in WO_BOSS_Y]
    rib = L.xz_prism(L.rect(WO_X - bx / 2.0 - 4.0, WO_Z, 10.0, 4.0), y1 - 0.5, ym)          # żebro kołnierz–króciec
    out = L.fuse(flange, body, spig, bead, *bosses, rib)
    px, pz, pr = WO_PORT
    cuts = [L.xz_prism(L.rect(WO_X, WO_Z, px, pz, pr), y0 - 1.0, y2 - 3.0),                    # kanał
            L.cyl("X", si, sl + bx / 2.0 + 1.0, (xs0 - sl - 1.0, ym, WO_Z))]                      # przelot króćca
    for (dx, dz) in E.WOUTLET_SCREWS:
        cuts.append(L.cyl("Y", 9.0, WO_FLANGE_T + 2.0, (WO_X + dx, y0 - 1.0, WO_Z + dz)))       # otwory M8 (luz ⌀9)
    for y in WO_BOSS_Y:                                                                          # gwinty nadlewów M10×1 (D)
        cuts.append(L.tapped_hole_tool(10.0, 1.0, 11.0, (WO_X, y, WO_Z + bz / 2.0 + WO_BOSS[1]), (0, 0, -1)))
    gx, gz, gr, gw, gd = WO_GROOVE                                                               # rowek uszczelki w przylgi
    groove = L.cut(L.xz_prism(L.rect(WO_X, WO_Z, gx + gw, gz + gw, gr + gw / 2.0), y0 - 0.1, y0 + gd),
                   L.xz_prism(L.rect(WO_X, WO_Z, gx - gw, gz - gw, gr - gw / 2.0), y0 - 1.0, y0 + gd + 1.0))
    cuts.append(groove)
    return L.cut(out, *cuts)


def outlet_seal():
    """PES100130L – uszczelka profilowa króćca (pierścień o zarysie kwadratu z zaokrągleniami, w rowku kołnierza)."""
    gx, gz, gr, gw, gd = WO_GROOVE
    y0 = WO_FACE
    return L.cut(L.xz_prism(L.rect(WO_X, WO_Z, gx + gw, gz + gw, gr + gw / 2.0), y0, y0 + gd),
                 L.xz_prism(L.rect(WO_X, WO_Z, gx - gw, gz - gw, gr - gw / 2.0), y0 - 1.0, y0 + gd + 1.0))


def outlet_screw_frames():
    """(punkt oparcia łba, kierunek trzpienia) śrub FS108207L."""
    return [((WO_X + dx, WO_FACE + WO_FLANGE_T, WO_Z + dz), (0.0, -1.0, 0.0)) for (dx, dz) in E.WOUTLET_SCREWS]
