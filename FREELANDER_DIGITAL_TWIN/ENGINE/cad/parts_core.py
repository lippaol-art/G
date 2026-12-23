"""
Bryły zespołu korbowego i korpusu: blok cylindrów, pokrywy łożysk, panewki, podkładki oporowe, wał korbowy,
koło zamachowe z wieńcem, płyta tylna, obudowa tylnego uszczelniacza, zaślepki, dysze chłodzenia tłoków.

Bryły nieruchome (blok) budowane są od razu w układzie silnika (instancja w punkcie 0); ruchome i powtarzalne –
w układzie lokalnym opisanym w docstringu funkcji. Wymiary: engine_layout / params_l_series.json (statusy tam).
"""
from __future__ import annotations

import math

import cadquery as cq
import numpy as np

import cadlib as L
import engine_layout as E
import fasteners as F
from engine_layout import v

Vec = cq.Vector
RJ = v("main_journal_d") / 2.0            # 31,0 (C)
RPIN = v("crankpin_d") / 2.0              # 27,0 (C)
SHELL_T = v("bearing_shell_t")            # 1,8 (D)
RHOUSE = RJ + SHELL_T                     # gniazdo łożyska głównego
CAP_HALF_W = 58.0                         # połowa szerokości pokrywy łożyska (D)
BULK_T = 22.0                             # grubość ściany łożyskowej / pokrywy (D)
GALLERY = (-91.0, 62.0)                   # główny kanał olejowy ⌀10 (y, z) w żebrze zewnętrznym ściany −Y – D
MAIN_FEED_D = 6.0                         # wiercenia zasilania łożysk głównych: od żebra przez kanał do szczytu gniazda
GALLERY_RIB_R = 12.0                      # promień żebra kanału głównego (sięga y −103; chłodnica oleju tuż obok) – D
FEED_SEAT_DEPTH = 6.7                     # głębokość pogłębienia ⌀8 pod kulkę: dno 0,3 mm nad kanałem ⌀10 (przy 7,0 – styczne,
                                          # krawędź zdegenerowana); kulka oparta na krawędzi otworu ⌀6, 0,05 mm pod powierzchnią
MAIN_FEED_BALL_D = 8.0                    # kulka zaślepiająca wejście wiercenia (część bloku LCF104180, nie w katalogu) – D
CAP_BOLT_TAP = 28.0                       # głębokość gwintu śrub pokryw łożysk (pozostawia ≥ 2,5 mm do wierceń zasilania) – D
CKP_YZ = (40.0, 117.9)                    # oś czujnika położenia wału (y, z): r = 124,5 = promień otworów wieńca
                                          # impulsowego w czole koła zamachowego (czujnik osiowy) – D
CKP_BORE = (18.5, 25.0)                   # otwór korpusu czujnika w bloku: średnica, głębokość – D
GEARBOX_BOLTS = [(-80.0, 205.0), (80.0, 205.0)]   # M12 obudowy sprzęgła: tylko górne – dolna część bloku leży w obrysie koła zamachowego – D
# (górna prawa śruba obudowy sprzęgła pominięta: w tym miejscu leży tylna osłona paska pompy – konflikt założeń D)
COOLER_BOSSES = [(-108.0, 95.0, 10), (78.0, 95.0, 10), (-10.0, 95.0, 8)]   # (x, z, M) na ścianie −Y – D (nad skrzynią korbową);
# łapy odsunięte od końców chłodnicy tak, by łby M10 nie zachodziły na nadlewy śrub pokryw (M6×25, gwint 18 mm)
CORE_PLUGS = [(x, s) for s in (-1, 1) for x in (E.XC[0], E.XC[1], E.XC[3])]     # 6 szt. (B: liczba) – położenie D
CORE_PLUG_Z = 165.0
JET_POS = [(xc - 14.0, -78.0, 92.0) for xc in E.XC]          # dysze chłodzenia tłoków: czoło nadlewu (y) i oś śruby – D
# Rurka dyszy biegnie nad obwiednią ruchu stopy korbowodu (luz ≥ 4 mm), końcówka leży poza tłokiem w DMP (r ≥ 46 od osi
# cylindra) i strzela 25° do osi cylindra przez wybranie w dolnej krawędzi tulei (wybranie kończy się ≥ 18 mm poniżej
# najniższego położenia pierścienia zgarniającego) – ZAŁOŻENIE konstrukcyjne.
JET_TILT = math.radians(25.0)
JET_N_LOCAL = (0.0, math.sin(JET_TILT), math.cos(JET_TILT))
JET_TIP_LOCAL = (0.0, 34.0, -5.0)          # wylot dyszy (układ lokalny dyszy: przylga oczka y = 0, oś śruby w 0, wnętrze +Y)
JET_D_LOCAL = tuple(t - 8.0 * n for t, n in zip(JET_TIP_LOCAL, JET_N_LOCAL))   # początek prostego odcinka końcówki
BACKPLATE_DOWELS = [(-72.0, -52.0), (72.0, -52.0)]
# Płaszcz wodny bloku (D): wnęka wokół zespołu cylindrów (syjamskich – bez przepływu między tulejami) od z 120 do
# płyty górnej (DECK − 8); ścianka tulei 5,75 mm (r 48 wokół osi cylindra), ścianka zewnętrzna 5 mm (|y| 77 przy ścianie
# ±82), kolumny śrub głowicy r 11 (ścianka ≥ 5,5 mm do gwintu M11) połączone ze ścianą zewnętrzną, dno 10 mm nad
# wnęką skrzyni korbowej (z 110). Wlot cieczy od pompy – z pompą (w opracowaniu).
# Końce x ±192: ≥ 3,5 mm do wiercenia zasilania oleju głowicy (x −199,2) z przodu i do gniazda czujnika położenia wału z tyłu.
JACKET_X = (-192.0, 192.0)
JACKET_Y = 77.0
JACKET_Z = (120.0, E.DECK - 8.0)
JACKET_CORNER_R = 20.0
JACKET_BORE_R = 48.0
JACKET_COLUMN_R = 11.0
JACKET_DRAIN_HW = 22.0                    # poszerzone kolumny przy śrubach −Y nr 2–4: pionowe spływy oleju ⌀8 (ścianka ≥ 2,8)
JACKET_DRAIN_Y = -54.0
DRAIN_F_Z = 104.0                         # spływy −Y: od płaszczyzny bloku do wnęki skrzyni korbowej (strop z 110)
DRAIN_R_Z = 36.0                          # spływy narożne +Y: do komory przedniej/tylnej (strop z 40)
HEADFEED_D = 7.0                          # wiercenie zasilania oleju głowicy: od gniazda dławika do kanału głównego – D
CORE_OPEN_D = 26.0                        # przelot od gniazda zaślepki rdzenia do płaszcza (otwór po rdzeniu)
REAR_PASSAGE_D = 22.0                     # kanał od płaszcza do tylnej zaślepki rdzenia ERR6164
CKP_KEEP_R = CKP_BORE[0] / 2.0 + 3.5      # nadlew odlewu wokół gniazda czujnika położenia wału wewnątrz płaszcza (ścianka 3,5)
# Powrót oleju z turbosprężarki (D): otwór ⌀14 z przylgi y +100 (strona kolektorów i turbosprężarki) do wnęki skrzyni
# korbowej między ścianami łożysk 4–5 (x 160 – z dala od dyszy chłodzenia tłoka 4), 2 gwinty M6 kołnierza przewodu.
TURBO_RET = (160.0, 100.0)                # (x, z)
TURBO_RET_FACE = 100.0
TURBO_RET_DIR = (0.0, -1.0, 0.0)          # kierunek wiercenia (w głąb bloku)
TURBO_RET_SCREWS_DZ = (-17.0, 17.0)                              # CAM7824L (y, z) – D
GEARBOX_DOWELS_LOW = [(-84.0, -60.0), (84.0, -60.0)]                            # BDU1649L – D (otwór ⌀14 nad płaszczyzną miski)
GEARBOX_DOWELS_UP = [(-78.0, 150.0), (78.0, 150.0)]                             # FRC2482 – D
BACKPLATE_CSK = [(-62.0, -60.0), (62.0, -60.0), (-80.0, 110.0), (80.0, 110.0)]  # CDU1346L ×4 – D
BACKPLATE_PAN = (0.0, 130.0)                                                    # SS106120ML – D
REAR_GALLERY_PLUG = GALLERY
REAR_CORE_PLUG = (0.0, 175.0)
PUMP_EAR = dict(x0=E.BLOCK_X1 - 22.0, x1=E.BLOCK_X1)                           # ucho mocowania pompy wtryskowej – D


FRONT_FLANGE_T = 10.0                                                           # grubość kołnierza czołowego bloku – D
EAR_LUGS = [p for p in E.RCOVER_LUGS if p[0] * E.PUMP_SIDE > 100.0]            # zaczepy osłony tylnej na uchu pompy
BLOCK_RLUGS = [p for p in E.RCOVER_LUGS if p[1] < E.DECK]                       # zaczepy osłony tylnej na bloku


BACKPLATE_CIRCLES = [(0.0, 0.0, 168.0), (-95.0, 175.0, 30.0), (95.0, 175.0, 30.0)]


def _in_backplate(y, z, r=6.5):
    """Czy okrąg (y, z, r) zachodzi na płytę tylną (wtedy płyta ma otwór/wycięcie)."""
    q, n = L.hull_boundary(BACKPLATE_CIRCLES, n_line=200, n_arc=360)
    i = int(np.argmin(np.linalg.norm(q - np.array((y, z)), axis=1)))
    return float(np.dot(np.array((y, z)) - q[i], n[i])) < r


COOLER_BOSS_FACE = -100.0                 # czoła nadlewów mocowania chłodnicy oleju (y)
FRONT_WALL_HOLE_D = 48.0                  # otwór wału w ścianie czołowej (czop ⌀45) – tylna ściana komory pompy
PICKUP_BOSS = (-208.0, -177.0, -6.0, 33.0, E.SKIRT_Z, -48.0)   # nadlew gniazda smoka pod pokrywą łożyska nr 1
PICKUP_BOSS_LOW = (25.0, 37.0, -57.0)     # poszerzenie dolnej części nadlewu (y0, y1, z_top) – pod łbem śruby pokrywy
PICKUP_PORT = (-190.0, 15.0)              # (x, y) gniazdo rury smoka (⌀20, oring CDU1344L) w płaszczyźnie miski
PICKUP_SCREWS = [(-190.0, -1.0), (-190.0, 31.0)]               # FS106181ML (M6×18): łby poza rurą ⌀16
SUCTION_Z = -58.0                         # poziomy kanał ssawny: od czoła bloku do gniazda smoka
SPILL_YZ = (-68.0, -35.0)                 # spust zaworu redukcyjnego pompy do skrzyni korbowej
# Obrys poprzeczny bloku (połówka, (y, z)): dół (kołnierz miski) ±100, wybrzuszenie ±104 na wysokości osi wału (ściana
# ≥ 5,3 mm wokół wnęki skrzyni korbowej), ściany ±93 z kanałem olejowym, ściany cylindrów ±82 do płaszczyzny głowicy (obrys
# uszczelki ±76 – C) – D
BLOCK_HALF = [(E.SKIRT_HW, E.SKIRT_Z), (E.SKIRT_HW, -50.0), (104.0, -36.0), (104.0, 2.0), (93.0, 26.0), (93.0, 98.0),
              (82.0, 112.0), (82.0, E.DECK)]


def wall_y(z):
    """Połowa szerokości obrysu bloku na wysokości z (bez nadlewów)."""
    for (y0, z0), (y1, z1) in zip(BLOCK_HALF, BLOCK_HALF[1:]):
        if z0 <= z <= z1 and z1 > z0:
            return y0 + (y1 - y0) * (z - z0) / (z1 - z0)
    raise ValueError(z)


# Bagnet: uchwyt wystaje z przodu silnika (−Y) po stronie rozrządu – zdjęcie komory silnika właściciela i zdjęcie silnika
# L-Series w Wikimedia Commons (uchwyt tuż za alternatorem) – C; rurka wygięta w S ze wspornikiem pod górnym końcem – rysunek
# JLR EABYDA1A (C). Wejście do bloku i trasa – D: komora przednia (x −208…−197, jedyne miejsce bez ruchu korbowodów), wejście
# 30° od pionu, między filtrem oleju a pokrywą chłodnicy, przed rurą ERR7141L.
DIPSTICK_SIDE = -1
DIPSTICK_X = -200.5                       # środek między przednią ścianą miski (x −203) a ścianą łożyskową (x −197)
DIPSTICK_TILT = math.radians(30.0)        # odchylenie osi otworu bagnetu od pionu (ku środkowi silnika)
DIPSTICK_P0 = (DIPSTICK_X, DIPSTICK_SIDE * wall_y(2.0), 2.0)     # przecięcie osi z zewnętrzną powierzchnią ściany
DIPSTICK_DIR = (0.0, -DIPSTICK_SIDE * math.sin(DIPSTICK_TILT), -math.cos(DIPSTICK_TILT))   # w głąb bloku
DIPSTICK_TUBE_D = 10.0                    # rurka ERR5646L ⌀10 × 1 – D
FRONT_CHAMBER_HW = 80.0                   # połowa szerokości komory przedniej i tylnej (x między ścianą czołową a łożyskową)
DIPSTICK_PASS_L = (abs(DIPSTICK_P0[1]) - FRONT_CHAMBER_HW) / abs(DIPSTICK_DIR[1]) + 12.0   # wiercenie do wnętrza komory przedniej
COOLER_RETURN_PORT = (160.0, 62.0)        # (x, z) gniazdo rury ERR7140L (z chłodnicy do kanału głównego)
COOLER_RETURN_FACE = -105.0               # czoło nadlewu gniazda (poza żebrem kanału głównego, które sięga y −103)
INLET_KIDNEY = (29.0, 38.0, -70.0, 70.0)  # wnęka ssawna pompy w czole bloku: r_wewn, r_zewn, φ0, φ1 [°] (φ od +Y ku +Z)


def _kidney(r0, r1, a0, a1, cy=0.0, cz=0.0, n=24):
    """Zarys nerki (wycinek pierścienia) w płaszczyźnie YZ."""
    pts = [(cy + r1 * math.cos(math.radians(a0 + (a1 - a0) * k / n)), cz + r1 * math.sin(math.radians(a0 + (a1 - a0) * k / n)))
           for k in range(n + 1)]
    pts += [(cy + r0 * math.cos(math.radians(a1 - (a1 - a0) * k / n)), cz + r0 * math.sin(math.radians(a1 - (a1 - a0) * k / n)))
            for k in range(n + 1)]
    return pts


def _pt(p, d, s):
    return (p[0] + d[0] * s, p[1] + d[1] * s, p[2] + d[2] * s)


def _lube_adds():
    """Nadlewy układu smarowania na bloku (D)."""
    out = []
    gy, gz = GALLERY
    rib = L.cyl("X", 2 * GALLERY_RIB_R, E.BLOCK_X1 - E.BLOCK_X0, (E.BLOCK_X0, gy, gz))   # żebro kanału głównego
    out.append(rib.intersect(L.box(E.BLOCK_X0 - 1, E.BLOCK_X1 + 1, -200, -82.0, gz - 20, gz + 20)))
    out.append(L.cyl("Y", 20.0, 15.0, (COOLER_RETURN_PORT[0], COOLER_RETURN_FACE, COOLER_RETURN_PORT[1])))   # nadlew gniazda powrotu
    o = tuple(-c for c in DIPSTICK_DIR)
    out.append(L.cyl_between(_pt(DIPSTICK_P0, DIPSTICK_DIR, 8.0), _pt(DIPSTICK_P0, o, 14.0), 18.0))   # nadlew rurki bagnetu
    return out


def _lube_post_adds():
    """Nadlewy dodawane po wycięciu skrzyni korbowej (inaczej zostałyby usunięte razem z wnęką)."""
    x0, x1, y0, y1, z0, z1 = PICKUP_BOSS
    ly0, ly1, lz = PICKUP_BOSS_LOW
    boss = L.fuse(L.box(x0 - 2.0, x1, y0, y1, z0, z1), L.box(x0 - 2.0, x1, ly0, ly1, z0, lz))   # gniazdo smoka
    return [boss]


def _lube_cuts():
    """Kanały i gwinty układu smarowania w bloku (D)."""
    X0 = E.BLOCK_X0
    out = []
    r0, r1, a0, a1 = INLET_KIDNEY
    out.append(L.yz_prism(_kidney(r0, r1, a0, a1), X0 - 1.0, X0 + 4.0))               # wnęka ssawna w czole bloku
    out.append(L.yz_prism(L.slot((PICKUP_PORT[1], SUCTION_Z), (13.5, -31.0), 4.5), X0 - 1.0, X0 + 4.0))   # rowek do wnęki
    out.append(L.cyl("X", 10.0, PICKUP_PORT[0] - X0 + 5.0, (X0 - 1.0, PICKUP_PORT[1], SUCTION_Z)))       # kanał ssawny
    out.append(L.hole_tool(20.0, 17.0, (PICKUP_PORT[0], PICKUP_PORT[1], E.SKIRT_Z), (0, 0, 1), point=False, csink=21.0))   # gniazdo smoka
    for (x, y) in PICKUP_SCREWS:
        out.append(L.tapped_hole_tool(6.0, 1.0, 16.0, (x, y, E.SKIRT_Z), (0, 0, 1)))
    out.append(L.cyl("X", 8.0, E.END_WALL + 2.0, (X0 - 1.0, *SPILL_YZ)))             # spust zaworu redukcyjnego
    o = tuple(-c for c in DIPSTICK_DIR)
    out.append(L.cyl_between(_pt(DIPSTICK_P0, o, 15.0), DIPSTICK_P0, DIPSTICK_TUBE_D + 0.2))    # gniazdo rurki bagnetu
    out.append(L.cyl_between(_pt(DIPSTICK_P0, o, 0.5), _pt(DIPSTICK_P0, DIPSTICK_DIR, DIPSTICK_PASS_L), 7.5))   # przejście pręta
    out.append(L.hole_tool(10.2, 18.0, (COOLER_RETURN_PORT[0], COOLER_RETURN_FACE, COOLER_RETURN_PORT[1]), (0, 1, 0), point=False))
    return out


def _timing_bosses():
    """Nadlewy na czole bloku (napinacz, rolka, osłony) i tyle (zaczepy osłony paska pompy)."""
    X0, X1, B = E.BLOCK_X0, E.BLOCK_X1, E.TIMING_BOSS_X
    xi = E.FCOVER_INNER_X[1]
    # kołnierz czołowy pod uszczelki osłony wewnętrznej (obrys osłony + 3 mm; blok w talii ma tylko ±82) – D
    flange = L.yz_prism(L.circle_hull(E.front_cover_circles(3.0)), X0, X0 + FRONT_FLANGE_T).intersect(
        L.box(X0 - 1, X0 + FRONT_FLANGE_T + 1, -200, 200, 98.0, E.DECK))
    out = [flange, L.xboss(*E.TENS_PIVOT, 26.0, X0, B), L.xboss(*E.TENS_LOCK, 24.0, X0, B), L.xboss(*E.IDLER_POS, 22.0, X0, B)]
    out += [L.xboss(y, z, 14.0, X0, xi) for (y, z) in E.FCOVER_INNER_LOWER_SCREWS + E.FCOVER_LOWER_TOWERS]
    out += [L.xboss(y, z, 12.0, X1, E.RCOVER_LUG_FACE) for (y, z) in BLOCK_RLUGS]
    return out


def _timing_taps():
    X0, X1, B = E.BLOCK_X0, E.BLOCK_X1, E.TIMING_BOSS_X
    xi = E.FCOVER_INNER_X[1]
    out = [L.tapped_hole_tool(10.0, 1.5, E.TAP_M10_PIVOT, (B, *E.TENS_PIVOT), (1, 0, 0)),
           L.tapped_hole_tool(10.0, 1.5, E.TAP_M10_LOCK, (B, *E.TENS_LOCK), (1, 0, 0)),
           L.tapped_hole_tool(10.0, 1.5, E.TAP_M10_STUD, (B, *E.IDLER_POS), (1, 0, 0))]
    out += [L.tapped_hole_tool(6.0, 1.0, E.TAP_M6_INNER, (xi, y, z), (1, 0, 0)) for (y, z) in E.FCOVER_INNER_LOWER_SCREWS]
    out += [L.tapped_hole_tool(6.0, 1.0, E.TAP_M6_TOWER_BLOCK, (xi, y, z), (1, 0, 0)) for (y, z) in E.FCOVER_LOWER_TOWERS]
    out += [L.tapped_hole_tool(6.0, 1.0, E.TAP_M6_RLUG, (E.RCOVER_LUG_FACE, y, z), (-1, 0, 0)) for (y, z) in BLOCK_RLUGS]
    return out


# ----------------------------------------------------------------------------------------------
# Blok cylindrów
# ----------------------------------------------------------------------------------------------
# Wnęka skrzyni korbowej między ścianami łożyskowymi (połówka, (y, z)): obwiednia ruchu stopy korbowodu z pokrywą,
# śrubami i nakrętkami (krok 2°) oraz przeciwciężarów (r 80,5) + luz 3,5 mm; sprawdzone: luz ≥ 3 mm na całym obwodzie.
CRANKCASE_HALF = [(80.0, -71.0), (82.3, -57.0), (85.3, -53.0), (87.9, -49.0), (90.0, -45.0), (91.7, -41.0), (93.7, -37.0),
                  (94.8, -33.0), (95.9, -29.0), (96.4, -25.0), (96.7, -21.0), (96.7, -13.0), (96.5, -9.0), (96.0, -5.0),
                  (95.6, -1.0), (95.1, 3.0), (94.0, 7.0), (92.4, 11.0), (91.1, 15.0), (89.8, 19.0), (88.6, 23.0), (87.4, 27.0),
                  (86.1, 31.0), (84.9, 35.0), (83.7, 39.0), (82.5, 43.0), (81.3, 47.0), (80.0, 110.0)]


def _cavity_profile():
    return [(y, z) for (y, z) in CRANKCASE_HALF] + [(-y, z) for (y, z) in CRANKCASE_HALF[::-1]]


def _block_profile():
    return [(-y, z) for (y, z) in BLOCK_HALF[::-1]] + BLOCK_HALF


def main_feed_line():
    """Wiercenie zasilania łożyska głównego (w płaszczyźnie ściany łożyskowej): od szczytu gniazda (0, RHOUSE) przez środek
    kanału głównego do powierzchni żebra. Zwraca (punkt w gnieździe, wektor jednostkowy ku żebru, t wyjścia z żebra)."""
    gy, gz = GALLERY
    by, bz = 0.0, RHOUSE
    n = math.hypot(gy - by, gz - bz)
    u = ((gy - by) / n, (gz - bz) / n)
    return (by, bz), u, n + GALLERY_RIB_R             # żebro: walec R12 wokół osi kanału


def main_feed_ball_pos(x):
    (by, bz), u, t_exit = main_feed_line()
    rb = MAIN_FEED_BALL_D / 2.0
    t_seat = t_exit - FEED_SEAT_DEPTH                 # dno pogłębienia ⌀8
    t_c = t_seat + math.sqrt(rb ** 2 - (MAIN_FEED_D / 2.0) ** 2)
    return (x, by + u[0] * t_c, bz + u[1] * t_c)


def gallery_ball_plug():
    """Kulka stalowa ⌀8 zaślepiająca wiercenie zasilania łożyska (wciśnięta, oparta na krawędzi otworu ⌀6) – D."""
    return cq.Solid.makeSphere(MAIN_FEED_BALL_D / 2.0, Vec(0, 0, 0), angleDegrees1=-90, angleDegrees2=90)


def _wpump_bosses():
    """Nadlewy mocowania obudowy pompy cieczy ERR6249 i przelotu cieczy (bok −Y, przód) – czoło y = WP_PAD_FACE – D."""
    out = [L.cyl("Y", 20.0, 10.0, (bx, E.WP_PAD_FACE, bz)) for (bx, bz) in E.WP_BOLTS]
    px, pz = E.WP_PORT
    out.append(L.cyl("Y", 26.0, 10.0, (px, E.WP_PAD_FACE, pz)))
    return out


def _wpump_cuts():
    """Gwinty M8 śrub obudowy pompy cieczy i przelot ⌀12 do płaszcza wodnego (nazwy jak w kontroli ścianek)."""
    t = {f"TAP.WP.{i}": L.tapped_hole_tool(8.0, 1.25, E.WP_BOLT_TAP, (bx, E.WP_PAD_FACE, bz), (0, 1, 0))
         for i, (bx, bz) in enumerate(E.WP_BOLTS, 1)}
    px, pz = E.WP_PORT
    t["WPORT"] = L.hole_tool(E.WP_PORT_D, 14.0, (px, E.WP_PAD_FACE, pz), (0, 1, 0), point=False)
    return t


def water_jacket_tool():
    """Wnęka płaszcza wodnego (bez przelotów do zaślepek): obrys prostokąta z zaokrągleniami minus otoczki cylindrów
    i kolumny śrub głowicy."""
    x0, x1 = JACKET_X
    z0, z1 = JACKET_Z
    outer = L.xy_prism(L.rect((x0 + x1) / 2, 0.0, x1 - x0, 2 * JACKET_Y, JACKET_CORNER_R), z0, z1)
    keep = [L.cyl("Z", 2 * JACKET_BORE_R, z1 - z0 + 2.0, (xc, 0.0, z0 - 1.0)) for xc in E.XC]
    keep += [L.cyl("Z", 2 * JACKET_COLUMN_R, z1 - z0 + 2.0, (x, y, z0 - 1.0)) for (x, y) in E.HEAD_BOLTS]
    # kolumny śrub głowicy połączone ze ścianą zewnętrzną (bez cienkiego rdzenia między kolumną a ścianą)
    keep += [L.box(x - JACKET_COLUMN_R, x + JACKET_COLUMN_R, min(y, math.copysign(90.0, y)), max(y, math.copysign(90.0, y)),
                   z0 - 1.0, z1 + 1.0) for (x, y) in E.HEAD_BOLTS]
    keep += [L.box(x - JACKET_DRAIN_HW, x + JACKET_DRAIN_HW, -90.0, JACKET_DRAIN_Y, z0 - 1.0, z1 + 1.0) for x in E.HG_FRONT_X]
    keep.append(L.cyl("X", 2 * CKP_KEEP_R, E.BLOCK_X1 - 186.0, (186.0, *CKP_YZ)))
    # nadlewy ⌀18 ślepych gwintów śrub obudowy pompy cieczy wewnątrz płaszcza (ścianka 5 mm za dnem gwintu)
    keep += [L.cyl("Y", 18.0, E.WP_BOLT_TAP + 8.0, (bx, E.WP_PAD_FACE - 1.0, bz)) for (bx, bz) in E.WP_BOLTS]
    return L.cut(outer, *keep)


def water_jacket_openings():
    """Przeloty płaszcza: do 6 gniazd zaślepek bocznych (⌀26) i kanał do tylnej zaślepki (⌀22)."""
    out = []
    for (x, s) in CORE_PLUGS:
        out.append(L.cyl("Y", CORE_OPEN_D, 8.0, (x, 72.0 if s > 0 else -80.0, CORE_PLUG_Z)))
    out.append(L.cyl("X", REAR_PASSAGE_D, 26.0, (190.0, *REAR_CORE_PLUG)))
    return out


def deck_tools():
    """Otwory płaszczyzny bloku pod głowicę wg otworów uszczelki: woda (WATER.n – przez płytę górną do płaszcza), spływy oleju
    (DRAIN.Fn – do skrzyni korbowej, DRAIN.Rn – do komory przedniej/tylnej) i zasilanie oleju głowicy (HEADFEED)."""
    D = E.DECK
    t = {}
    n = 0
    for (x, y, d) in E.HG_HOLES:
        n += 1
        t[f"WATER.{n}"] = L.cyl("Z", d, D - JACKET_Z[1] + 2.0, (x, y, JACKET_Z[1] - 1.0))
    for (x, y, ln, w) in E.HG_SLOTS:
        n += 1
        t[f"WATER.{n}"] = L.xy_prism(L.slot(*E.hg_slot(x, y, ln, w)), JACKET_Z[1] - 1.0, D + 1.0)
    for i, (x, y) in enumerate(E.DRAINS_F, 1):
        t[f"DRAIN.F{i}"] = L.cyl("Z", E.DRAIN_D, D + 1.0 - DRAIN_F_Z, (x, y, DRAIN_F_Z))
    for i, (x, y) in enumerate(E.DRAINS_R, 1):
        t[f"DRAIN.R{i}"] = L.cyl("Z", E.DRAIN_D, D + 1.0 - DRAIN_R_Z, (x, y, DRAIN_R_Z))
    fx, fy = E.HEAD_OIL_FEED
    t["HEADFEED"] = L.fuse(L.hole_tool(11.0, 6.0, (fx, fy, D), (0, 0, -1), point=False),          # gniazdo dławika
                           L.cyl_between((fx, fy, D - 5.0), (fx, GALLERY[0] + 1.5, GALLERY[1]), HEADFEED_D))   # do kanału głównego
    return t


def block_wall_tools():
    """Nazwane narzędzia wnęk bloku sąsiadujących z płaszczem wodnym – do kontroli minimalnej grubości ścianki
    (check_interference: walls). Te same wywołania i wymiary co w cyl_block(); EXTERIOR – otoczenie obrysu bloku bez
    nadlewów (wynik zachowawczy: nadlewy tylko pogrubiają ściankę). Gniazda zaślepek rdzeni i otwory wodne płyty są
    połączone z płaszczem celowo – nie są sprawdzane."""
    X0, X1, D, Z0 = E.BLOCK_X0, E.BLOCK_X1, E.DECK, E.SKIRT_Z
    t = {"JACKET": water_jacket_tool()}
    t["EXTERIOR"] = L.cut(L.box(X0 - 40.0, X1 + 40.0, -150.0, 150.0, 100.0, D + 20.0), L.yz_prism(_block_profile(), X0, X1))
    cav = [L.yz_prism(_cavity_profile(), E.MAIN_X[k] + BULK_T / 2, E.MAIN_X[k + 1] - BULK_T / 2) for k in range(4)]
    t["CRANKCASE"] = L.fuse(*cav)
    for c, xc in enumerate(E.XC, 1):
        t[f"BORE.{c}"] = L.cyl("Z", v("bore"), D - 70.0 + 1.0, (xc, 0.0, 70.0))
    for i, (x, y) in enumerate(E.HEAD_BOLTS, 1):
        t[f"HBOLT.{i}"] = L.tapped_hole_tool(v("head_bolt_d"), v("head_bolt_pitch"), 98.0, (x, y, D), (0, 0, -1))
    for i, (x, y) in enumerate(E.HEAD_DOWELS, 1):
        t[f"HDOWEL.{i}"] = L.hole_tool(14.1, 8.0, (x, y, D), (0, 0, -1), point=False)
    t.update(deck_tools())
    t["GALLERY"] = L.hole_tool(10.0, X1 - X0 + 2.0, (X1 + 1.0, *GALLERY), (-1, 0, 0), point=False)
    t["CKP"] = L.fuse(L.hole_tool(CKP_BORE[0], CKP_BORE[1], (X1, *CKP_YZ), (-1, 0, 0)),
                      L.tapped_hole_tool(6.0, 1.0, 12.0, (X1, CKP_YZ[0] + 16.0, CKP_YZ[1]), (-1, 0, 0)))
    tx, tz = TURBO_RET
    t["TURBO_RET"] = L.hole_tool(14.0, 22.0, (tx, TURBO_RET_FACE, tz), TURBO_RET_DIR, point=False)
    for i, dz in enumerate(TURBO_RET_SCREWS_DZ, 1):
        t[f"TAP.TURBO.{i}"] = L.tapped_hole_tool(6.0, 1.0, 12.0, (tx, TURBO_RET_FACE, tz + dz), TURBO_RET_DIR)
    for i, (y, z) in enumerate(BACKPLATE_DOWELS + GEARBOX_DOWELS_UP, 1):
        t[f"DOWEL.R{i}"] = L.hole_tool(10.0, 10.0, (X1, y, z), (-1, 0, 0), point=False)
    for i, (y, z) in enumerate(GEARBOX_BOLTS, 1):
        t[f"GBBOLT.{i}"] = L.tapped_hole_tool(12.0, 1.75, 24.0, (X1, y, z), (-1, 0, 0))
    for i, (y, z) in enumerate(BACKPLATE_CSK, 1):
        t[f"BPLATE.{i}"] = L.tapped_hole_tool(8.0, 1.25, 14.0, (X1, y, z), (-1, 0, 0))
    for i, tool in enumerate(_timing_taps(), 1):
        t[f"TAP.TIMING.{i}"] = tool
    for i, (x, z, m) in enumerate(COOLER_BOSSES, 1):
        t[f"TAP.COOLER.{i}"] = L.tapped_hole_tool(m, F.pitch(m), 18.0, (x, COOLER_BOSS_FACE, z), (0, 1, 0))
    py, pz = E.PUMP_AXIS
    t["FIP_HUB"] = L.cyl("X", 64.0, 30.0, (PUMP_EAR["x0"] - 2, py, pz))
    t.update(_wpump_cuts())
    return t


# pary sąsiednich wnęk poza płaszczem: gwinty obudowy pompy cieczy, spływy oleju, zasilanie głowicy, otwory wodne płyty
WP_WALL_PAIRS = [("TAP.WP.1", "HEADFEED"), ("TAP.WP.2", "HEADFEED"), ("TAP.WP.3", "HEADFEED"), ("TAP.WP.3", "HBOLT.1"),
                 ("TAP.WP.3", "WPORT"), ("WPORT", "HBOLT.1")]


def _deck_pairs():
    """Pary otworów płaszczyzny bloku bliższych niż 30 mm (osie): śruby głowicy, woda, spływy, zasilanie, gładzie."""
    pos = {f"HBOLT.{i}": p for i, p in enumerate(E.HEAD_BOLTS, 1)}
    pos.update({f"WATER.{i}": (h[0], h[1]) for i, h in enumerate(list(E.HG_HOLES) + list(E.HG_SLOTS), 1)})
    pos.update({f"DRAIN.F{i}": p for i, p in enumerate(E.DRAINS_F, 1)})
    pos.update({f"DRAIN.R{i}": p for i, p in enumerate(E.DRAINS_R, 1)})
    pos["HEADFEED"] = E.HEAD_OIL_FEED
    ks = sorted(pos)
    out = [(a, b) for i, a in enumerate(ks) for b in ks[i + 1:] if math.dist(pos[a], pos[b]) < 30.0]
    out += [(k, f"BORE.{c}") for k in ks for c, xc in enumerate(E.XC, 1) if math.dist(pos[k], (xc, 0.0)) < 75.0]
    return out + [("DRAIN.R2", "CKP"), ("HEADFEED", "HDOWEL.1")]


def block_wall_pairs():
    """Pary (płaszcz, wnęka) i pary sąsiednich wnęk, między którymi musi zostać ścianka. Przelot WPORT i otwory WATER są
    połączone z płaszczem celowo."""
    skip = ("JACKET", "WPORT")
    return [("JACKET", k) for k in block_wall_tools() if k not in skip and not k.startswith("WATER.")] + WP_WALL_PAIRS + _deck_pairs()


def cyl_block():
    X0, X1, D, Z0 = E.BLOCK_X0, E.BLOCK_X1, E.DECK, E.SKIRT_Z
    body = L.yz_prism(_block_profile(), X0, X1)
    env = L.xy_prism(L.rect((X0 + X1) / 2, 0, X1 - X0, 2 * 104.0, 10.0), Z0 - 1, D + 1)
    body = body.intersect(env)
    adds = []
    for x in E.MAIN_X:                                   # żebra na ścianach bocznych (wysokość ścian łożyskowych)
        for s in (-1, 1):
            rib = [(s * 89, Z0 + 13), (s * 94, Z0 + 13), (s * 94, 96), (s * 86, 112), (s * 86, D - 12), (s * 81, D - 5),
                   (s * 81, 112), (s * 89, 98)]
            adds.append(L.yz_prism(rib, x - 4.0, x + 4.0))
    for (x, z, m) in COOLER_BOSSES:                      # nadlewy mocowania chłodnicy oleju (−Y): czoło y = −100
        adds.append(L.cyl("Y", 2.4 * m + 6, 12.0, (x, COOLER_BOSS_FACE, z)))
    for (x, s) in CORE_PLUGS:                            # nadlewy pod zaślepki rdzeni
        adds.append(L.cyl("Y", 44.0, 6.0, (x, 82.0 if s > 0 else -88.0, CORE_PLUG_Z)))
    # ucho mocowania pompy wtryskowej (tył, strona pompy E.PUMP_SIDE) – ZAŁOŻENIE konstrukcyjne
    py, pz = E.PUMP_AXIS
    sy = E.PUMP_SIDE
    ear = L.circle_hull([(sy * 60.0, 150.0, 18.0), (sy * 60.0, 205.0, 18.0), (py, pz, 46.0)] + [(y, z, 8.0) for (y, z) in EAR_LUGS])
    adds.append(L.yz_prism(ear, PUMP_EAR["x0"], PUMP_EAR["x1"]))
    tx, tz = TURBO_RET                                   # nadlew przylgi powrotu oleju z turbosprężarki (wnęka przycina wnętrze)
    ty0, ty1 = sorted((TURBO_RET_FACE, TURBO_RET_FACE + 20.0 * TURBO_RET_DIR[1]))   # nadlew 20 mm w głąb od przylgi
    adds.append(L.xz_prism(L.rect(tx, tz, 26.0, 2 * max(TURBO_RET_SCREWS_DZ) + 16.0, 8.0), ty0, ty1))
    adds += _wpump_bosses()
    adds += _lube_adds()
    adds += _timing_bosses()
    body = L.fuse(body, *adds)

    # skrzynia korbowa: wnęki między ścianami łożyskowymi, gniazda pokryw, końcówki
    cav = []
    for k in range(4):
        cav.append(L.yz_prism(_cavity_profile(), E.MAIN_X[k] + BULK_T / 2, E.MAIN_X[k + 1] - BULK_T / 2))
    hc = FRONT_CHAMBER_HW                                                                   # komory czołowe (bagnet – przednia)
    cav.append(L.box(X0 + E.END_WALL, E.MAIN_X[0] - BULK_T / 2, -hc, hc, Z0 - 1, 40))
    cav.append(L.box(E.MAIN_X[4] + BULK_T / 2, X1 - E.END_WALL, -hc, hc, Z0 - 1, 40))
    for x in E.MAIN_X:
        cav.append(L.box(x - BULK_T / 2 - 0.1, x + BULK_T / 2 + 0.1, -CAP_HALF_W, CAP_HALF_W, Z0 - 1, 0))
    body = L.cut(body, *cav)
    barrels = [L.cyl("Z", v("bore") + 13.0, 111 - 78, (xc, 0, 78)) for xc in E.XC]
    body = L.fuse(body, *barrels, *_lube_post_adds())
    cuts = [L.cyl("Z", v("bore"), D - 70 + 1, (xc, 0, 70)) for xc in E.XC]
    for xc in E.XC:                                      # fazka wejściowa gładzi
        cuts.append(L.revolve([(0, D - 1.0), (v("bore") / 2, D - 1.0), (v("bore") / 2 + 1.0, D + 0.01), (0, D + 0.01)]).translate(Vec(xc, 0, 0)))
    cuts.append(L.cyl("X", 2 * RHOUSE, X1 - X0 - E.END_WALL + 2, (X0 + E.END_WALL - 1, 0, 0)))
    cuts += [_tang_notch(x, True) for x in E.MAIN_X]                                  # wycięcia pod noski panewek
    cuts.append(L.cyl("X", FRONT_WALL_HOLE_D, E.END_WALL + 2, (X0 - 1, 0, 0)))          # przejście czopu uszczelniacza ⌀45
    cuts.append(L.cyl("X", 104.0, E.END_WALL + 2, (X1 - E.END_WALL - 1, 0, 0)))
    # płaszczyzna bloku: śruby głowicy, tuleje ustalające, otwory wodne, zasilanie oleju, spływy
    for (x, y) in E.HEAD_BOLTS:
        cuts.append(L.tapped_hole_tool(v("head_bolt_d"), v("head_bolt_pitch"), 98.0, (x, y, D), (0, 0, -1)))
    for (x, y) in E.HEAD_DOWELS:
        cuts.append(L.hole_tool(14.1, 8.0, (x, y, D), (0, 0, -1), point=False))
    cuts += list(deck_tools().values())                                                    # woda, spływy, zasilanie oleju głowicy
    (by, bz), u, t_exit = main_feed_line()                                                 # zasilanie łożysk głównych
    for x in E.MAIN_X:
        cuts.append(L.cyl_between((x, by - 2.0 * u[0], bz - 2.0 * u[1]), (x, by + u[0] * (t_exit + 2.0), bz + u[1] * (t_exit + 2.0)), MAIN_FEED_D))
        cuts.append(L.cyl_between((x, by + u[0] * (t_exit - FEED_SEAT_DEPTH), bz + u[1] * (t_exit - FEED_SEAT_DEPTH)),
                                  (x, by + u[0] * (t_exit + 2.0), bz + u[1] * (t_exit + 2.0)), MAIN_FEED_BALL_D))
    # kołnierz miski: 17 otworów M8
    for (x, y) in E.SUMP_BOLTS:
        cuts.append(L.tapped_hole_tool(8.0, 1.25, 20.0, (x, y, Z0), (0, 0, 1)))
    # śruby i tuleje pokryw łożysk
    for x in E.MAIN_X:
        for y in (-E.MAINCAP_BOLT_Y, E.MAINCAP_BOLT_Y):
            cuts.append(L.tapped_hole_tool(10.0, 1.5, CAP_BOLT_TAP, (x, y, 0.0), (0, 0, 1)))
            cuts.append(L.hole_tool(14.1, 6.0, (x, y, 0.0), (0, 0, 1), point=False))
    # czoło (−X): pompa oleju
    for (y, z) in E.OILPUMP_BOLTS_M6:
        cuts.append(L.tapped_hole_tool(6.0, 1.0, 14.0, (X0, y, z), (1, 0, 0)))
    cuts.append(L.tapped_hole_tool(6.0, 1.0, 22.0, (X0, *E.OILPUMP_BOLT_M6X40), (1, 0, 0)))
    cuts.append(L.tapped_hole_tool(10.0, 1.5, 26.0, (X0, *E.OILPUMP_BOLT_M10), (1, 0, 0)))
    for (y, z) in E.OILPUMP_DOWELS:
        cuts.append(L.hole_tool(8.0, 8.0, (X0, y, z), (1, 0, 0), point=False))
    # tył (+X): obudowa uszczelniacza, kołki płyty/skrzyni, korki, czujnik położenia wału
    for (y, z) in E.REARSEAL_SCREWS:
        cuts.append(L.tapped_hole_tool(6.0, 1.0, 13.0, (X1, y, z), (-1, 0, 0)))
    for (y, z) in BACKPLATE_DOWELS + GEARBOX_DOWELS_UP:
        cuts.append(L.hole_tool(10.0, 10.0, (X1, y, z), (-1, 0, 0), point=False))
    for (y, z) in GEARBOX_DOWELS_LOW:
        cuts.append(L.hole_tool(14.0, 12.0, (X1, y, z), (-1, 0, 0), point=False))
    for (y, z) in BACKPLATE_CSK:
        cuts.append(L.tapped_hole_tool(8.0, 1.25, 14.0, (X1, y, z), (-1, 0, 0)))
        cuts.append(L.hole_tool(6.75, 4.0, (X1, y, z), (-1, 0, 0), csink=12.0, point=False))         # stożek łba wchodzi w blok (płyta 2,5 mm)
    cuts.append(L.tapped_hole_tool(6.0, 1.0, 12.0, (X1, *BACKPLATE_PAN), (-1, 0, 0)))
    for (y, z) in GEARBOX_BOLTS:
        cuts.append(L.tapped_hole_tool(12.0, 1.75, 24.0, (X1, y, z), (-1, 0, 0)))                       # śruby obudowy sprzęgła (skrzynia)
    cuts.append(L.tapped_hole_tool(16.0, 1.5, 12.0, (X1, *REAR_GALLERY_PLUG), (-1, 0, 0)))          # korek LYQ100120L (M16×1,5 – D)
    cuts.append(L.hole_tool(30.0, 9.0, (X1, *REAR_CORE_PLUG), (-1, 0, 0), point=False))
    cuts.append(L.tapped_hole_tool(6.0, 1.0, 12.0, (X1, CKP_YZ[0] + 16.0, CKP_YZ[1]), (-1, 0, 0)))
    cuts.append(L.hole_tool(CKP_BORE[0], CKP_BORE[1], (X1, *CKP_YZ), (-1, 0, 0)))
    cuts += _timing_taps()
    # ucho pompy wtryskowej: otwór piasty i 3 gwinty M8 kołnierza
    py, pz = E.PUMP_AXIS
    cuts.append(L.cyl("X", 64.0, 30.0, (PUMP_EAR["x0"] - 2, py, pz)))
    for a in (90, 210, 330):
        cuts.append(L.tapped_hole_tool(8.0, 1.25, 19.5, (PUMP_EAR["x0"], py + 42 * math.cos(math.radians(a)),
                                                           pz + 42 * math.sin(math.radians(a))), (1, 0, 0)))
    # boki: zaślepki rdzeni, chłodnica oleju, czujniki, bagnet, powrót oleju z turbo, kanał oleju z tyłu
    for (x, s) in CORE_PLUGS:
        cuts.append(L.hole_tool(35.0, 9.0, (x, s * 88.0, CORE_PLUG_Z), (0, -s, 0), point=False))
    cuts += list(_wpump_cuts().values())
    for (x, z, m) in COOLER_BOSSES:
        cuts.append(L.tapped_hole_tool(m, F.pitch(m), 18.0, (x, COOLER_BOSS_FACE, z), (0, 1, 0)))
    cuts += _lube_cuts()
    cuts.append(L.hole_tool(14.0, 22.0, (tx, TURBO_RET_FACE, tz), TURBO_RET_DIR, point=False))    # powrót oleju z turbo → skrzynia
    for dz in TURBO_RET_SCREWS_DZ:
        cuts.append(L.tapped_hole_tool(6.0, 1.0, 12.0, (tx, TURBO_RET_FACE, tz + dz), TURBO_RET_DIR))
    cuts.append(L.hole_tool(10.0, X1 - X0 + 2.0, (X1 + 1.0, *GALLERY), (-1, 0, 0), point=False))  # główny kanał olejowy (przelotowy)
    for (x, y, z) in JET_POS:                                                                  # gwinty śrub dysz chłodzenia
        cuts.append(L.tapped_hole_tool(8.0, 1.25, 10.0, (x, y, z), (0, -1, 0)))
        cuts.append(L.cyl_between((x, -86.0, z), (x, GALLERY[0] + 1.0, GALLERY[1]), 5.0))                # zasilanie z kanału
        d = _pt((x, y, z), JET_D_LOCAL, 1.0)
        n = JET_N_LOCAL
        cuts.append(L.cyl_between(_pt(d, n, -4.0), _pt(d, n, 20.0), 11.0))                    # wybranie tulei pod natrysk
    body = L.cut(body, *cuts)
    body = L.cut(body, water_jacket_tool(), *water_jacket_openings())          # płaszcz wodny z przelotami (D)
    # nadlewy pod dysze chłodzenia (wewnątrz skrzyni)
    pads = [L.cyl("Y", 20.0, 3.0, (x, y - 3.0, z)).cut(L.cyl("Y", 6.8, 6.0, (x, y - 4.0, z))) for (x, y, z) in JET_POS]
    return L.fuse(body, *pads)


# ----------------------------------------------------------------------------------------------
# Pokrywy łożysk, panewki, podkładki oporowe
# ----------------------------------------------------------------------------------------------
PICKUP_BRACKET_TAP = (0.0, -25.0)          # (x, y) lokalnie: gwint M6 śruby wspornika smoka (FS106127ML) – pokrywa nr 1


def main_cap(thrust=False, pickup_tap=False):
    """Układ lokalny: oś wału = oś X, środek pokrywy w 0; pokrywa poniżej płaszczyzny podziału z = 0.
    thrust – pokrywa środkowa: na obu czołach wycięcia pod języczki półpierścieni oporowych (półpierścienie leżą na czołach);
    pickup_tap – pokrywa nr 1 (przednia) z gwintem M6 pod wspornik rury smoka."""
    W, H, r = CAP_HALF_W, E.MAINCAP_H, RHOUSE
    m = (0.0, -r)
    segs = [("L", (-W, 0), (-r, 0)), ("A", (-r, 0), m, (r, 0)), ("L", (r, 0), (W, 0)), ("L", (W, 0), (W, -26)),
            ("L", (W, -26), (W - 8, -H)), ("L", (W - 8, -H), (-W + 8, -H)), ("L", (-W + 8, -H), (-W, -26)), ("L", (-W, -26), (-W, 0))]
    cap = L.yz_prism(segs, -BULK_T / 2, BULK_T / 2)
    pockets = []
    for s in (-1, 1):                       # odciążenia boczne
        pk = L.rpoly([(s * 14.0, -H + 7), (s * 30.0, -H + 7), (s * 40.0, -24.0)], 3.0)
        for x0, x1 in ((BULK_T / 2 - 3.0, BULK_T / 2 + 1), (-BULK_T / 2 - 1, -BULK_T / 2 + 3.0)):
            pockets.append(L.yz_prism(pk, x0, x1))
    for y in (-E.MAINCAP_BOLT_Y, E.MAINCAP_BOLT_Y):
        pockets.append(L.hole_tool(11.0, H + 2, (0, y, -H), (0, 0, 1), point=False))
        pockets.append(L.hole_tool(14.1, 6.0, (0, y, 0.0), (0, 0, -1), point=False))
        pockets.append(L.hole_tool(22.0, 0.8, (0, y, -H), (0, 0, 1), point=False))
    pockets.append(L.hole_tool(6.0, 10.0, (0, 0, -r), (0, 0, -1)))                     # otwór smarowania (dół panewki)
    pockets.append(_tang_notch(0.0, False))                                              # wycięcie pod nosek panewki
    if pickup_tap:
        pockets.append(L.tapped_hole_tool(6.0, 1.0, 10.0, (PICKUP_BRACKET_TAP[0], PICKUP_BRACKET_TAP[1], -H), (0, 0, 1)))
    if thrust:
        for sgn in (-1.0, 1.0):                          # gniazda języczków półpierścieni (blokada obrotu)
            xa = sgn * BULK_T / 2
            pockets.append(L.box(min(xa, xa - sgn * (THRUST_TAB[0] + 0.3)), max(xa, xa - sgn * (THRUST_TAB[0] + 0.3)),
                                 -THRUST_TAB[1] / 2 - 0.3, THRUST_TAB[1] / 2 + 0.3, -THRUST_TAB_Z[1] - 0.3, -THRUST_TAB_Z[0] + 0.3))
    cap = L.cut(cap, *pockets)
    return L.try_chamfer(cap, "|X", 0.8)


SHELL_W = 20.0
SHELL_TANG_X = (SHELL_W / 2 - 5.5, SHELL_W / 2 - 1.5)   # nosek ustalający (x 4,5…8,5) – wycięcia w bloku i pokrywach
BRG_CLEAR = 0.02                                       # luz promieniowy łożyska (film olejowy, luz średnicowy 0,04) – D


def _tang_notch(x, upper):
    """Wycięcie pod nosek panewki w gnieździe (blok: upper=True, pokrywa: False), strona −Y."""
    z0, z1 = (0.0, 3.4) if upper else (-3.4, 0.0)
    return L.box(x + SHELL_TANG_X[0] - 0.3, x + SHELL_TANG_X[1] + 0.3, -RHOUSE - 1.6, -RHOUSE + 0.2, z0, z1)


def main_shell(upper=True):
    """Półpanewka łożyska głównego: górna (w bloku, z rowkiem i otworem olejowym) lub dolna (w pokrywie).
    Średnica wewnętrzna = czop + 0,04 (luz olejowy, D); krawędzie wewnętrzne fazowane 0,8 × 45° (omija promienie
    przejścia czop–ramię wału)."""
    w = SHELL_W
    sh = L.half_tube_x(RJ + BRG_CLEAR, RHOUSE, -w / 2, w / 2, upper=upper)
    for xe, sgn in ((-w / 2, 1.0), (w / 2, -1.0)):
        sh = L.cut(sh, L.revolve([(0.0, xe - sgn * 0.01), (RJ + BRG_CLEAR + 0.8, xe - sgn * 0.01), (0.0, xe + sgn * (RJ + 0.8))],
                                 axis="X"))
    zt = (0.0, 3.0) if upper else (-3.0, 0.0)
    tang = L.box(SHELL_TANG_X[0], SHELL_TANG_X[1], -RHOUSE - 1.2, -RHOUSE + 0.5, *zt)
    sh = L.fuse(sh, tang)
    if upper:
        groove = L.half_tube_x(RJ - 1, RJ + 0.9, -2.0, 2.0, upper=True)
        hole = L.cyl("Z", 5.0, 10.0, (0, 0, RJ - 2))
        sh = L.cut(sh, groove, hole)
    return sh


THRUST_T = 2.3      # grubość półpierścienia oporowego (D); półpierścienie leżą na czołach pokrywy środkowej
THRUST_TAB = (1.5, 6.0)          # języczek: wysięg poza tylne czoło, szerokość (D)
THRUST_TAB_Z = (36.0, 42.0)      # zakres promieniowy języczka (w osi symetrii półpierścienia)


def thrust_washer():
    """Półpierścień oporowy (górny), grubość 2,3 mm, z dwoma rowkami olejowymi na czole x = 0 (strona wału)
    i języczkiem ustalającym na czole tylnym (x = t) – wchodzi w wycięcie pokrywy."""
    t = THRUST_T
    ring = L.half_tube_x(RHOUSE - 0.5 + 0.6, 46.0, 0.0, t, upper=True)
    ring = L.fuse(ring, L.box(t - 0.5, t + THRUST_TAB[0], -THRUST_TAB[1] / 2, THRUST_TAB[1] / 2, *THRUST_TAB_Z))
    grooves = []
    for a in (55.0, 125.0):
        c = (0.0, 40.0 * math.cos(math.radians(a)), 40.0 * math.sin(math.radians(a)))
        grooves.append(L.box(-1, 0.6, -2.5, 2.5, -8, 8).rotate(Vec(0, 0, 0), Vec(1, 0, 0), a - 90).translate(Vec(*c)))
    return L.cut(ring, *grooves)


# ----------------------------------------------------------------------------------------------
# Wał korbowy
# ----------------------------------------------------------------------------------------------
def _pin_yz(c):
    ph = math.radians(v("crank_pin_phase_deg")[c])
    return (-E.R * math.sin(ph), E.R * math.cos(ph))


def _web(x0, x1, phase_deg):
    """Ramię z przeciwciężarem (zarys w YZ; czop korbowy w kierunku +Z przed obrotem)."""
    R = E.R
    hub = L.circle_hull([(0.0, 0.0, 44.0), (0.0, R, RPIN + 9.0)])
    rc = v("counterweight_r")
    P = lambda r, a: (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))   # noqa: E731
    cw = [("A", P(rc, 210), P(rc, 270), P(rc, 330)), ("L", P(rc, 330), P(36, 12)), ("L", P(36, 12), P(36, 168)),
          ("L", P(36, 168), P(rc, 210))]
    w = L.fuse(L.yz_prism(hub, x0, x1), L.yz_prism(cw, x0, x1))
    w = L.try_chamfer(w, "|X", 1.5)
    return w.rotate(Vec(0, 0, 0), Vec(1, 0, 0), phase_deg)


def crankshaft():
    """Układ lokalny = układ silnika (oś X, początek w połowie długości). Czop korbowy cylindra c w (−R·sinφ, R·cosφ)."""
    JW, JWT, WT = E.JW, v("thrust_journal_w"), v("crank_web_t")
    f = 2.5
    parts, cuts = [], []
    jw = [JW, JW, JWT, JW, JW]
    for k, x in enumerate(E.MAIN_X):
        parts.append(L.cyl("X", 2 * RJ, jw[k], (x - jw[k] / 2, 0, 0)))
        if k > 0:
            parts.append(L.fillet_ring(RJ, f, x - jw[k] / 2, outward=False))
        if k < 4:
            parts.append(L.fillet_ring(RJ, f, x + jw[k] / 2, outward=True))
    for c, xc in enumerate(E.XC):
        ph = v("crank_pin_phase_deg")[c]
        y, z = _pin_yz(c)
        xa = E.MAIN_X[c] + jw[c] / 2
        xb = E.MAIN_X[c + 1] - jw[c + 1] / 2
        wt_a = WT - ((JWT - JW) / 2 if c == 2 else 0.0)
        wt_b = WT - ((JWT - JW) / 2 if c + 1 == 2 else 0.0)
        pa, pb = xa + wt_a, xb - wt_b
        parts.append(_web(xa, pa, ph))
        parts.append(_web(pb, xb, ph))
        parts.append(L.cyl("X", 2 * RPIN, pb - pa, (pa, y, z)))
        parts.append(L.fillet_ring(RPIN, f, pa, outward=False, axis_pos=(y, z)))
        parts.append(L.fillet_ring(RPIN, f, pb, outward=True, axis_pos=(y, z)))
        # wiercenie olejowe: czop główny c → czop korbowy c (przelotowe przez czop korbowy)
        a = math.atan2(z, y) + math.radians(35)
        A = (E.MAIN_X[c] + 3.0, RJ * math.cos(a), RJ * math.sin(a))
        B = (xc - 3.0, y, z)
        u = Vec(*B) - Vec(*A)
        u = u.normalized()
        p0 = Vec(*A) - u * 4.0
        p1 = Vec(*B) + u * (RPIN + 3.0)
        cuts.append(L.cyl_between((p0.x, p0.y, p0.z), (p1.x, p1.y, p1.z), 6.0))
    # przód: czop uszczelniacza (z płaskami napędu pompy oleju), gniazdo koła zębatego z wpustem, gniazdo koła pasowego
    x_front = E.MAIN_X[0] - JW / 2
    x_shoulder = E.CRANK_SHOULDER_X                       # ⌀45 od tyłu uszczelniacza; z przodu ⌀35 (piasta koła)
    x_gear_end = E.DAMPER_X1 + 4.0
    x_nose = E.DAMPER_X1 - E.DAMPER_W - 2.0
    parts.append(L.cyl("X", 45.0, x_front - x_shoulder, (x_shoulder, 0, 0)))
    parts.append(L.cyl("X", 35.0, x_shoulder - x_gear_end + 0.5, (x_gear_end, 0, 0)))
    parts.append(L.cyl("X", 32.0, x_gear_end - x_nose + 0.5, (x_nose, 0, 0)))
    cuts.append(L.box(x_shoulder - 0.5, E.BLOCK_X0 + 2.0, -30, 30, 19.0, 30).fuse(
        L.box(x_shoulder - 0.5, E.BLOCK_X0 + 2.0, -30, 30, -30, -19.0)))                        # płaski napęd wirnika pompy
    cuts.append(L.box(E.BELT_X1 - 1.0, E.BELT_X0 + 3.0, -2.5, 2.5, 17.5 - 3.0, 18.0))            # rowek wpustu
    cuts.append(L.hole_tool(12.5, 44.0, (x_nose, 0, 0), (1, 0, 0), csink=14.6))                # gwint M14×1,5 śruby koła (D);
    # pełna średnica wiercenia do x = −294: koniec śruby (−298) 4 mm przed dnem
    cuts.append(L.revolve([(0, x_nose - 0.1), (16.0 + 0.1, x_nose - 0.1), (16.0 + 0.1, x_nose + 1.0)], axis="X"))
    # tył: czop uszczelniacza i kołnierz koła zamachowego
    x_rear = E.MAIN_X[4] + JW / 2
    parts.append(L.cyl("X", 70.0, 12.5, (x_rear - 0.5, 0, 0)))
    parts.append(L.cyl("X", 80.0, 234.0 - x_rear - 12.0, (x_rear + 12.0, 0, 0)))
    parts.append(L.revolve([(0, 234.0), (50.0, 234.0), (50.0, E.REAR_X - 1.0), (49.0, E.REAR_X), (0, E.REAR_X)], axis="X"))
    for (y, z) in E.FLYWHEEL_BOLTS:
        cuts.append(L.tapped_hole_tool(10.0, 1.0, 18.0, (E.REAR_X, y, z), (-1, 0, 0)))
    cuts.append(L.hole_tool(8.0, 8.0, (E.REAR_X, *E.FLYWHEEL_DOWEL), (-1, 0, 0), point=False))  # kołek ustalający 12H1301L
    cuts.append(L.hole_tool(15.0, 16.0, (E.REAR_X, 0, 0), (-1, 0, 0), point=False))            # gniazdo łożyska pilotującego
    crank = L.fuse(*parts)
    return L.cut(crank, *cuts)


def crank_key():
    """Wpust czółenkowy/pryzmatyczny koła zębatego (LEK100080L): 5 × 5 × 25 – D. Układ lokalny: w rowku, oś X."""
    return L.try_fillet(L.box(-12.5, 12.5, -2.5, 2.5, 0.0, 5.0), "|Z", 2.4)


# ----------------------------------------------------------------------------------------------
# Koło zamachowe, wieniec, płyta tylna, obudowa uszczelniacza
# ----------------------------------------------------------------------------------------------
FW_T = E.FLYWHEEL_T
FW_RING_W = 14.0
FW_R_SEAT = 136.0


def flywheel():
    """Układ lokalny: x = 0 – powierzchnia przylegania do kołnierza wału, oś +X (w stronę skrzyni biegów)."""
    prof = [(20.0, 0.0), (58.0, 0.0), (58.0, 4.0), (FW_R_SEAT, 4.0), (FW_R_SEAT, FW_RING_W), (140.0, FW_RING_W),
            (140.0, FW_T - 1.0), (139.0, FW_T), (75.0, FW_T), (75.0, FW_T - 4.0), (58.0, FW_T - 4.0), (58.0, 22.0),
            (20.0, 22.0)]
    body = L.revolve(prof, axis="X")
    cuts = []
    for (y, z) in E.FLYWHEEL_BOLTS:
        cuts.append(L.hole_tool(10.5, 24.0, (-1.0, y, z), (1, 0, 0), point=False))
    cuts.append(L.hole_tool(8.0, 8.0, (-0.01, *E.FLYWHEEL_DOWEL), (1, 0, 0), point=False))
    for (y, z) in E.CLUTCH_DOWELS:
        cuts.append(L.hole_tool(8.0, 9.0, (FW_T, y, z), (-1, 0, 0), point=False))
    for k in range(6):                                    # gwinty śrub docisku sprzęgła (śruby – zestaw sprzęgła)
        a = math.radians(15 + 60 * k)
        cuts.append(L.tapped_hole_tool(8.0, 1.25, 14.0, (FW_T, 118.0 * math.cos(a), 118.0 * math.sin(a)), (-1, 0, 0)))
    for k in range(36):                                   # znaczniki koła impulsowego (36 − 2) – ZAŁOŻENIE
        if k in (0, 1):
            continue
        a = math.radians(10 * k)
        cuts.append(L.hole_tool(6.0, 5.0, (4.0, 124.5 * math.cos(a), 124.5 * math.sin(a)), (1, 0, 0), point=False))
    for k in range(6):                                    # otwory wyważające / odciążenia
        a = math.radians(30 * (2 * k + 1))
        cuts.append(L.hole_tool(18.0, 14.0, (4.0, 98.0 * math.cos(a), 98.0 * math.sin(a)), (1, 0, 0)))
    return L.cut(body, *cuts)


def ring_gear():
    """Wieniec zębaty (DAM8566L) – układ lokalny jak koło zamachowe; fazki zębów od strony rozrusznika (−X)."""
    pl = L.plane("YZ", (0.0, 0, 0))
    f = L.poly_face(pl, L.spur_ring_outline(int(E.RING_Z), E.RING_M), holes=[(0.0, 0.0, FW_R_SEAT)])
    ring = L.extrude(f, Vec(FW_RING_W, 0, 0))
    ra = E.RING_RP + E.RING_M
    env = L.revolve([(FW_R_SEAT - 1, -0.1), (ra - 2.2, -0.1), (ra + 0.1, 2.0), (ra + 0.1, FW_RING_W + 0.1), (FW_R_SEAT - 1, FW_RING_W + 0.1)], axis="X")
    return ring.intersect(env)


def backplate():
    """Płyta tylna silnika (ERR6157), blacha 2,5 mm w x ∈ [X1, X1 + 2,5] – zarys D."""
    X1, t = E.BLOCK_X1, E.BACKPLATE_T
    outline = L.circle_hull(BACKPLATE_CIRCLES)
    holes = [(0.0, 0.0, E.REARSEAL_R + 14.0)]
    holes += [(y, z, 5.1) for (y, z) in BACKPLATE_DOWELS + GEARBOX_DOWELS_UP] + [(y, z, 7.1) for (y, z) in GEARBOX_DOWELS_LOW]
    holes += [(y, z, 6.6) for (y, z) in GEARBOX_BOLTS]
    holes += [(y, z, 6.5) for (y, z) in E.RCOVER_LUGS if _in_backplate(y, z)]       # przejście nadlewu zaczepu osłony
    holes += [(CKP_YZ[0], CKP_YZ[1], 10.0), (CKP_YZ[0] + 16.0, CKP_YZ[1], 3.4), (*BACKPLATE_PAN, 3.4), (*REAR_CORE_PLUG, 16.0)]
    plate = L.yz_prism(outline, X1, X1 + t)
    bead = L.revolve([(128.0, X1 + t - 0.01), (134.0, X1 + t - 0.01), (132.0, X1 + t + 1.2), (130.0, X1 + t + 1.2)], axis="X")
    plate = L.fuse(plate, bead)
    cuts = [L.hole_tool(8.6, t + 3, (X1 + t + 1.2, y, z), (-1, 0, 0), csink=16.4 + 2.4, point=False) for (y, z) in BACKPLATE_CSK]
    cuts += [L.cyl("X", 2 * h[2], t + 4, (X1 - 1, h[0], h[1])) for h in holes]
    cuts.append(L.cyl("X", 84.0, t + 4, (X1 - 1, *E.STARTER_AXIS)))
    cuts.append(L.cyl("X", 14.0, 3.0, (X1 + t, *BACKPLATE_PAN)))                        # przerwa w przetłoczeniu pod łeb wkrętu SS106120ML
    zf = E.SKIRT_Z - E.SUMP_FLANGE_T                                                   # wycięcia pod łby tylnych śrub miski
    for (x, y) in E.SUMP_BOLTS:
        if x > X1 - 12.0:
            cuts.append(L.box(X1 - 1, X1 + t + 1, y - 9.5, y + 9.5, zf - 10.0, zf + 0.5))
    return L.cut(plate, *cuts)


def rear_seal_housing():
    """Obudowa tylnego uszczelniacza wału z uszczelniaczem (ERR7028): x ∈ [X1, X1 + 10]."""
    X1 = E.BLOCK_X1
    outline = L.circle_hull([(y, z, 9.5) for (y, z) in E.REARSEAL_SCREWS] + [(0.0, 0.0, 66.0)])
    body = L.yz_prism(outline, X1, X1 + 10.0, holes=[(0.0, 0.0, 50.0)])
    spigot = L.tube("X", 103.6, 100.0, 6.0, (X1 - 6.0, 0, 0))
    cuts = [L.hole_tool(6.6, 12.0, (X1 + 10.0, y, z), (-1, 0, 0), point=False) for (y, z) in E.REARSEAL_SCREWS]
    housing = L.cut(L.fuse(body, spigot), *cuts)
    seal = L.revolve([(40.0, X1 + 1.5), (50.0, X1 + 1.5), (50.0, X1 + 9.0), (44.0, X1 + 9.0), (40.4, X1 + 7.0),
                      (40.0, X1 + 5.0), (41.5, X1 + 3.5)], axis="X")
    return L.fuse(housing, seal)


def core_plug(d, depth=8.0, t=1.5):
    """Zaślepka miseczkowa: układ lokalny – oś +Z na zewnątrz, dno w z = 0, krawędź w z = depth."""
    r = d / 2.0
    return L.revolve([(0, 0.0), (r - t, 0.0), (r - t, depth - t), (r, depth - t), (r, depth), (r - t - 0.6, depth),
                      (r - t - 0.6, t), (0, t + 1.2)])


def cooling_jet():
    """Dysza chłodzenia tłoka (ERR5197): oczko banjo ⌀18 × 9 (oś Y, przylga y = 0, oczko w +Y), rurka ⌀6 × 1,2 wychodząca
    z dołu oczka, poprowadzona nad obwiednią korbowodu i zakończona końcówką ⌀5 skierowaną 20° do osi cylindra.
    Układ lokalny: środek przylgi oczka w 0 (w bloku: czoło nadlewu w JET_POS). Wymiary – D."""
    eye = L.tube("Y", 18.0, 8.2, 9.0, (0, 0.0, 0))
    eye = L.cut(eye, L.cut(L.cyl("Y", 9.0, 5.0, (0, 2.0, 0)), L.cyl("Y", 8.2, 6.0, (0, 1.5, 0))))   # rowek pierścieniowy
    d, n = JET_D_LOCAL, JET_N_LOCAL
    e = _pt(d, n, 5.0)
    pts = [(0.0, 4.5, -5.0), (0.0, 4.5, -13.0), (0.0, 24.0, -13.0), d, e]
    tb = L.bent_tube(pts, 6.0, 3.6, bend_r=4.0)
    nozzle = L.cut(L.cyl_between(e, _pt(e, n, 3.0), 5.0), L.cyl_between(_pt(e, n, -1.0), _pt(e, n, 4.0), 1.6))
    inlet = L.cyl_between((0.0, 4.5, -3.5), (0.0, 4.5, -6.0), 1.6)                          # przelot oczko → rurka
    return L.cut(L.fuse(eye, tb, nozzle), inlet)
