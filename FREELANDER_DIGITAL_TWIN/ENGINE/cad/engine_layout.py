"""
Układ silnika L-Series (20T2N): parametry, wymiary pochodne i WSPÓLNE współrzędne interfejsów
(otwory, osie, płaszczyzny montażowe) – z nich korzystają zarówno bryły części, jak i rozmieszczenie złączy,
dzięki czemu śruby trafiają dokładnie w otwory.

Układ współrzędnych silnika [mm]: X – oś wału (−X przód/pasek rozrządu, +X koło zamachowe),
Z – oś cylindrów (w górę), Y – poprzecznie (+Y strona kolektorów: dolotowego i wydechowego – rysunki JLR, C).
Początek: oś wału w połowie długości.
Statusy wymiarów: patrz params_l_series.json (B/C – źródła, D – założenia).
"""
from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPECS = {e["id"]: e for e in json.load(open(ROOT / "DATABASE/data/specs.json", encoding="utf-8"))["specs"]}
PARAMS = json.load(open(ROOT / "ENGINE/cad/params_l_series.json", encoding="utf-8"))
P = PARAMS["params"]
STATUS_ORDER = "ABCDE"

for k_par, k_spec in (("bore", "eng.bore"), ("stroke", "eng.stroke"), ("main_journal_d", "eng.main_journal_dia"),
                      ("crankpin_d", "eng.crankpin_dia")):
    assert abs(P[k_par]["value"] - SPECS[k_spec]["value"]) < 1e-9, f"{k_par}: params != specs"


def v(name):
    return P[name]["value"]


def pstat(*names):
    return max((P[n]["status"] for n in names), key=STATUS_ORDER.index)


# --- kinematyka i główne płaszczyzny
BORE, STROKE = v("bore"), v("stroke")
R = STROKE / 2.0                                   # 44,45 (B)
L = v("conrod_length")                             # D
S = v("bore_spacing")                              # D
CH = v("piston_compression_h")                     # D
XC = [(i - 1.5) * S for i in range(4)]             # osie cylindrów 1..4 (cyl. 1 od strony rozrządu)
DECK = R + L + CH                                  # płaszczyzna bloku (denko tłoka w GMP – bez wystawania, D)
GASKET_T = v("head_gasket_t")
HEAD_Z0 = DECK + GASKET_T                          # płaszczyzna dolna głowicy
VALVE_Z = HEAD_Z0 + v("valve_recess")              # płaszczyzna czoła grzybków (zagłębione w głowicy; zawór zamknięty)
TAPPET_Z = VALVE_Z + v("inlet_valve_len")          # płaszczyzna styku popychacz–trzonek
VALVE_FACE_Z = {"IN": VALVE_Z, "EX": TAPPET_Z - v("exhaust_valve_len")}   # czoła grzybków: końce trzonków obu zaworów w TAPPET_Z
                                                   # (zawór wydechowy krótszy o 0,3 mm → czoło 0,3 mm wyżej) – D
TAPPET_H = v("tappet_h")
CAM_Z = TAPPET_Z + TAPPET_H + v("cam_base_r")      # oś wałka rozrządu (= płaszczyzna podziału głowica/nośnik)
HEAD_H = v("head_h")
HEAD_TOP = HEAD_Z0 + HEAD_H                        # górna płaszczyzna nośnika wałka (podstawa pokrywy wałka)
HEAD_BOLT_SEAT_Z = HEAD_Z0 + v("head_bolt_seat_h")  # gniazda śrub głowicy (na półce głowicy, poza pokrywą)
SPRING_SEAT_Z = VALVE_Z + 40.0                     # gniazdo sprężyny zaworu (D)
SPRING_L = v("spring_installed_l")
INJ_TILT = math.radians(v("injector_tilt_deg"))
GLOW_TILT = math.radians(v("glow_plug_tilt_deg"))
VX = v("valve_x_offset")                           # zawory w rzędzie wzdłuż X: xc ± VX (który – patrz valve_x / CYL_SIGN)
MAIN_X = [XC[0] - S / 2 + k * S for k in range(5)] # czopy główne
JW = v("journal_w")
W = v("block_width")
HW = W / 2.0
SKIRT_Z = v("block_skirt_z")
BLOCK_X0 = XC[0] - S / 2 - v("block_end_margin")
BLOCK_X1 = XC[3] + S / 2 + v("block_end_margin")
HEAD_HW = HW - 3.0                                 # połowa szerokości głowicy
SUMP_FLANGE_T = 6.0
SUMP_Z1 = SKIRT_Z - v("sump_depth")

# --- napęd rozrządu (przód) – płaszczyzna pasa
OILPUMP_T = 20.0                                   # grubość obudowy pompy oleju (pokrywa przednia bloku) – D
FRONT_SEAL_W = 7.0                    # szerokość uszczelniacza WZX1915 (D)
CRANK_SHOULDER_X = BLOCK_X0 - OILPUMP_T + FRONT_SEAL_W   # −237: odsadzenie wału (⌀35 → ⌀45) = tył uszczelniacza;
                                      # warga uszczelniacza pracuje na piaście koła zębatego wału (⌀45) – D
BELT_W = v("front_belt_width")                     # 30 (C)
BELT_X0 = BLOCK_X0 - OILPUMP_T - 12.0              # tylna krawędź pasa przedniego
BELT_X1 = BELT_X0 - BELT_W                         # przednia krawędź (X maleje do przodu)
PITCH = v("front_belt_pitch")                      # 9,525 (C)
Z_CRANK_GEAR = v("crank_gear_teeth")               # D
Z_CAM_GEAR = int(Z_CRANK_GEAR * v("cam_gear_ratio"))
RP_CRANK = Z_CRANK_GEAR * PITCH / (2 * math.pi)
RP_CAM = Z_CAM_GEAR * PITCH / (2 * math.pi)
FRONT_TEETH = v("front_belt_teeth")                # 112 (B)
IDLER_POS = (-42.0, 140.0)                         # (y, z) rolki prowadzącej – D (dobrane tak, by napinacz pracował w połowie zakresu)
IDLER_R = 28.0
TENS_PIVOT = (71.3, 157.3)                         # oś wahacza napinacza – D
TENS_ARM = 50.0                                    # ramię ≥ promień rolki 30 + miseczka sprężyny 15 + luz 5 (bez kolizji osiowej)
TENS_R = 30.0
TENS_PHI_NOM = 114.98                              # kąt wahacza dla pasa 112 z.; dokładnie: parts_timing.TENS_PHI (test zgodności)
TENS_LOCK = (TENS_PIVOT[0], TENS_PIVOT[1] - 32.0)  # śruba blokująca w łukowym wycięciu wahacza – D
DAMPER_X1 = BELT_X1 - 10.0                         # tył koła pasowego z tłumikiem (przed osłoną dolną)
DAMPER_W = 40.0
ACC_X = DAMPER_X1 - DAMPER_W / 2                   # płaszczyzna napędu osprzętu (środek rowków)

# --- napęd pompy wtryskowej (tył)
RBELT_W = v("rear_belt_width")
RBELT_X0 = BLOCK_X1 + 14.0                         # przednia krawędź pasa tylnego
RBELT_X1 = RBELT_X0 + RBELT_W
Z_RCAM = v("pump_gear_teeth")
RP_RCAM = Z_RCAM * v("rear_belt_pitch") / (2 * math.pi)
# Strona pompy: −Y, przeciwna kolektorom. Opis fabryczny cytowany na forum LandyZone („The fuel injection pump […] is
# located on the front of the engine and driven by a belt from a pulley on the camshaft”) i wpisy o 2.0 Di z 1999 r.
# („turbo and EGR […] at the back of the engine”, „plenum chamber that sits atop the engine […] continues down the back
# as the inlet manifold”) – C. Pompa z przodu, kolektory z tyłu → pompa po stronie przeciwnej kolektorom. Dokładne
# położenie osi – D (po zmianie strony: lustrzane odbicie dawnego położenia na +Y).
PUMP_SIDE = -1
PUMP_AXIS = (-160.0, 180.0)                        # (y, z) osi pompy wtryskowej – D
RTENS_BOLT = (-7.0, 268.0)                         # oś śruby napinacza mimośrodowego (tylna ściana głowicy) – D
RTENS_ECC = 6.0                                    # mimośród napinacza – D
RTENS_R = 26.0                                     # rolka na łożysku cienkościennym 25×37×7 – D
RTENS_PSI_NOM = -121.30                            # kąt mimośrodu dla pasa REAR_TEETH (dokładnie: parts_timing.RTENS_PSI)
REAR_TEETH = 82                                    # liczba zębów pasa tylnego MVF100040 – D (najbliższa całkowita dla układu kół)

# --- tył: płyta, uszczelniacz, koło zamachowe
BACKPLATE_T = 2.5
REAR_X = BLOCK_X1 + 18.0                           # powierzchnia montażowa koła zamachowego (kołnierz wału)
FLYWHEEL_T = v("flywheel_t")
RING_Z, RING_M = v("flywheel_ring_teeth"), v("flywheel_ring_module")
RING_RP = RING_Z * RING_M / 2.0

# --- położenie osprzętu (D)
STARTER_AXIS = (-90.0, 131.0)                      # (y, z): |oś| = 158,9 ≈ r_p wieńca 147,5 + r_p zębnika (9 z., m 2,5) 11,25 – D
                                                   # UWAGA: rozrusznik niezamodelowany (tylko otwór w płycie i 2 gwinty);
                                                   # korpus w tym miejscu zachodziłby na pompę wtryskową (−Y) – do ustalenia
ALT_AXIS = (150.0, 20.0)
# Pompa cieczy: zespół współosiowy z pompą wspomagania – pompę wspomagania ustalają na obudowie pompy cieczy 2 kołki
# ERR3286 („DOWEL, steering pump locating – included in water pump housing and bracket”, katalog – B); „water pump
# hidden behind the power steering pump” (fragment wpisu na forum w wynikach wyszukiwania; strona niedostępna – C). Położenie na bloku – ZAŁOŻENIE (D): oś równoległa do wału, przód
# silnika po stronie −Y (przeciwnej kolektorom), w wolnej przestrzeni nad chłodnicą oleju (sprawdzone kontrolą kolizji); wylot do płaszcza
# wodnego bloku między kolumną śruby głowicy nr 1 a zaślepką rdzenia cylindra 1.
WPUMP_AXIS = (-144.0, 165.0)                       # (y, z) osi pompy cieczy i pompy wspomagania – D
WP_X_PAS = -214.0                                  # czoło przednie obudowy (przylga pompy wspomagania) – D
WP_X_REAR = -150.0                                 # czoło tylne obudowy (przylga kołnierza pompy cieczy) – D
WP_PAD_FACE = -90.0                                # przylga obudowy na nadlewach bloku (y) – D
WP_BOLTS = [(-205.0, 120.0), (-200.0, 205.0), (-186.0, 165.0)]   # (x, z) śrub M8 obudowa → blok (oś +Y) – D
WP_BOLT_TAP = 13.0                                 # głębokość gwintu M8 w bloku (żeliwo: wkręcenie 10 mm) – D
WP_PORT = (-165.0, 195.0)                          # (x, z) przelotu cieczy obudowa → płaszcz bloku – D
WP_PORT_D = 12.0
OILFILTER_POS = (-252.0, -117.0, 6.0)              # środek gniazda filtra (x, y czoła, z) na obudowie pompy, oś −Y – D
OILCOOLER_AXIS = (-137.0, 52.0)                    # (y, z) osi płaszcza chłodnicy oleju PBC101260 – D
# Turbosprężarka (jeszcze niezamodelowana): z tyłu silnika (strona kolektorów, +Y), przy końcu od skrzyni biegów (+X):
# „The turbo is to the LH side of the engine” (LandyZone, 2.0 Di 1999 – C; „LH” odczytane jako lewa strona pojazdu =
# strona skrzyni – D). Punkt orientacyjny – D.
TURBO_POS = (XC[3] + 40.0, HW + 140.0, HEAD_Z0 - 40.0)

# ----------------------------------------------------------------------------------------------
# Wzory otworów (wspólne dla części i złączy)
# ----------------------------------------------------------------------------------------------
HEAD_BOLT_Y = 62.0
HEAD_BOLTS = [(x, y) for x in MAIN_X for y in (-HEAD_BOLT_Y, HEAD_BOLT_Y)]          # 10 (B: liczba)
HEAD_OIL_FEED = (-216.0, -44.0)        # (x, y) zasilanie oleju głowicy w płaszczyźnie bloku (dławik LCL100010L): przednia
                                       # ściana czołowa, wiercenie ukośne do kanału głównego – położenie D
HEAD_DOWELS = [(MAIN_X[0], -HEAD_BOLT_Y), (MAIN_X[4], HEAD_BOLT_Y)]                  # współosiowe ze śrubami – D


def _lin(a, b, n):
    return [a + (b - a) * k / (n - 1) for k in range(n)]


SKIRT_HW = 100.0                                   # połowa szerokości dołu bloku = kołnierza miski (D)
SUMP_BOLT_Y = 91.0                                 # rząd boczny śrub miski: między skrzynią korbową a krawędzią (D)
SUMP_BOLTS = ([(x, -SUMP_BOLT_Y) for x in _lin(BLOCK_X0 + 18, BLOCK_X1 - 18, 6)] +
              [(x, SUMP_BOLT_Y) for x in _lin(BLOCK_X0 + 18, BLOCK_X1 - 18, 6)] +
              [(BLOCK_X0 + 7.0, y) for y in (-40.0, 0.0, 40.0)] +
              [(BLOCK_X1 - 7.0, y) for y in (-50.0, 50.0)])                          # 17 (B: liczba); rozkład D:
# z tyłu brak śruby środkowej – w osi leży gniazdo uszczelniacza tylnego (⌀104), gwint by się z nim przeciął
END_WALL = 16.0                                    # grubość ścian czołowych bloku (D)
MAINCAP_BOLT_Y = 45.0
MAINCAP_H = 44.0
CAMCOVER_BOLTS = [(x, s * 33.5) for s in (-1, 1) for x in _lin(BLOCK_X0 + 20, BLOCK_X1 - 20, 6)]   # 12 (B: liczba)
# y = ±33,5: oczko uszczelki (r 6,3) mieści się na listwie nośnika |y| 30…40; wiertło gwintu M6 ≥ 1 mm od tunelu wałka
CARRIER_HW = 40.0
CAM_JOURNAL_W = 18.0
CAM_TUNNEL_HW = 30.0
CAMCOVER_H = 40.0
GUIDE_Z0, GUIDE_Z1 = 253.0, SPRING_SEAT_Z + 11.0
CARRIER_BOLTS = [(MAIN_X[k], s * 25.0) for k in (0, 1, 3, 4) for s in (-1, 1)]       # 8 (B: liczba) – układ D
CARRIER_DOWELS = [(MAIN_X[2], 25.0), (MAIN_X[2], -25.0)]
ENGCOVER_SCREWS = [(XC[0] - 44.0, 0.0), (XC[3] + 10.0, 26.0), (XC[3] + 10.0, -26.0)]  # 3 (B: liczba) – położenie D
# (przedni wkręt 43,5 mm od osi wlewu: przelotka korka ⌀64 + nadlew ⌀16 + 2 mm luzu)
# (y, z) na czole bloku; liczba i rozmiary – katalog (B), rozmieszczenie – D
OILPUMP_BOLTS_M6 = [(-84.0, 34.0), (-84.0, -22.0), (-56.0, -60.0), (-20.0, -62.0), (56.0, -60.0), (84.0, -22.0), (84.0, 34.0)]
# (−20, −62): poza osią, bo w osi (x −217, y 0) wchodzi od dołu gwint przedniej środkowej śruby miski – D
OILPUMP_BOLT_M6X40 = (-40.0, 72.0)
OILPUMP_BOLT_M10 = (40.0, 72.0)
OILPUMP_DOWELS = [(76.0, 60.0), (-76.0, 60.0)]                                       # RH (+Y), LH (−Y) – D
REARSEAL_R = 64.0
REARSEAL_SCREWS = [(REARSEAL_R * math.cos(math.radians(a)), REARSEAL_R * math.sin(math.radians(a))) for a in (-90, -18, 54, 126, 198)]
FLYWHEEL_BOLT_PCD = 66.0   # D: śruby (gwintowane do r = 37,5) nie mogą przebić bieżni uszczelniacza tylnego ⌀80 (min. ścianka 2,5 mm)
FLYWHEEL_BOLTS = [(FLYWHEEL_BOLT_PCD / 2 * math.cos(math.radians(30 + 60 * k)), FLYWHEEL_BOLT_PCD / 2 * math.sin(math.radians(30 + 60 * k)))
                  for k in range(6)]
FLYWHEEL_DOWEL = (FLYWHEEL_BOLT_PCD / 2, 0.0)     # kołek 12H1301L na okręgu śrub, między śrubami 1 i 6 (D)
CLUTCH_DOWELS = [(108.0 * math.cos(math.radians(90 + 120 * k)), 108.0 * math.sin(math.radians(90 + 120 * k))) for k in range(3)]
CAMGEAR_DAMPER_SCREWS = [(25.0 * math.cos(math.radians(90 + 120 * k)), 25.0 * math.sin(math.radians(90 + 120 * k))) for k in range(3)]
RHUB_SCREWS = [(24.0 * math.cos(math.radians(45 + 90 * k)), 24.0 * math.sin(math.radians(45 + 90 * k))) for k in range(4)]
# ----------------------------------------------------------------------------------------------
# Kanały i kolektory. Oba kolektory po JEDNEJ stronie głowicy (+Y): wspólna uszczelka dolotu i wydechu LKJ100790
# (katalog Rimmer: ta sama uszczelka w sekcjach „inlet” i „exhaust manifold” – C) z 8 otworami w rzędzie (zdjęcie
# sprzedawcy: małe–duże–duże–małe–małe–duże–duże–małe), rysunki JLR LB0041 („Engine Stripped”) i LB0012A (głowica):
# 8 wylotów kanałów z kołkami na jednej ścianie bocznej – C. Kolejność zaworów wzdłuż głowicy W-D-D-W-W-D-D-W
# (wydech skrajnie i w środku): cylindry 2 i 4 są lustrzanym odbiciem cylindrów 1 i 3 (CYL_SIGN).
# Wysokości, średnice i rozstawy – D (zdjęcie uszczelki ±5…10 mm, kontrola ścianek głowicy).
# ----------------------------------------------------------------------------------------------
CYL_SIGN = [1, -1, 1, -1]                # +1: zawór dolotowy po stronie +X osi cylindra (cyl. 1 i 3), −1: odbicie (cyl. 2 i 4)


def cyl_sign(xc):
    """Znak układu zaworów cylindra o osi xc; dla x spoza osi cylindrów (części budowane w x = 0) – układ cylindra 1."""
    for k, x in enumerate(XC):
        if abs(x - xc) < 1e-6:
            return CYL_SIGN[k]
    return 1


def valve_x(xc, kind):
    """Oś zaworu: dolotowy xc + s·VX, wydechowy xc − s·VX."""
    s = cyl_sign(xc)
    return xc + s * VX if kind == "IN" else xc - s * VX


PORT_SIDE = 1                            # wyloty kanałów na ścianie +Y (dolot i wydech)
PORT_EXIT_DX = 23.5                      # oś wylotu: x = xc ± 23,5 (osiem wylotów co ≈ 46,5 mm – zdjęcie uszczelki: D)
PORT_D = {"IN": 27.0, "EX": 24.0}        # ⌀ kanału okrągłego (ograniczone ściankami do wtryskiwacza i śrub głowicy) – D
PORT_MID_DX = {"IN": 25.5, "EX": 27.0}   # x punktu środkowego osi kanału względem xc (kanał omija wtryskiwacz) – D
PORT_Z = {"IN": HEAD_Z0 + 35.0, "EX": HEAD_Z0 + 48.0}   # wysokość osi wylotu: wydech 13 mm wyżej (zdjęcie uszczelki – D)
PORT_MOUTH = {"IN": (34.0, 27.0, 9.0), "EX": (29.0, 21.0, 7.0)}  # wylot w ścianie: szer. (x), wys. (z), promień naroży – D
MANIFOLD_FACE = (-214.0, 214.0, HEAD_Z0 + 7.5, HEAD_Z0 + 73.5)  # obrobiona przylga kolektorów na ścianie +Y (x0, x1, z0, z1)
MANIFOLD_TAP = 16.0                      # głębokość gwintu M8 w głowicy – D
# 12 mocowań (katalog Rimmer, C: dolot – 4 śruby FT108301ML + 2 szpilki TE108101L z nakrętkami FN108046; wydech –
# 4 szpilki TE108101L z nakrętkami FN108046 i tulejkami LKS100150L + 2 śruby FT108301ML); rozmieszczenie wg otworów
# uszczelki na zdjęciu (D, symetrycznie): krawędź dolna – 4 szpilki wydechu między wylotami W i D każdego cylindra;
# krawędź górna – 6 mocowań dolotu przy parach wylotów D-D oraz 2 uszy kolektora wydechowego na końcach.
EXH_STUDS = [(xc - cyl_sign(xc) * 7.5, PORT_Z["IN"] - 17.5) for xc in XC]
EXH_SCREWS = [(-200.0, PORT_Z["EX"] + 14.0), (200.0, PORT_Z["EX"] + 14.0)]
INL_SCREWS = [(x, PORT_Z["EX"] + 14.0) for x in (-110.0, -55.0, 55.0, 110.0)]
INL_STUDS = [(x, PORT_Z["EX"] + 14.0) for x in (-81.0, 81.0)]
# Króciec wylotu cieczy PEQ100710L: ściana boczna +Y nad przylgą kolektorów, przy tylnym końcu głowicy. Rysunek JLR głowicy
# LB0012A – prostokątna przylga z 4 otworami na ścianie bocznej przy końcu głowicy; LB0041 – kolanko w tylnym narożu
# strony kolektorów, króciec węża skierowany do tyłu (odczyt rysunków – C/D). Położenie i wymiary – D.
WOUTLET_POS = (183.0, HEAD_HW, CAM_Z - 28.0)                                          # (x, y przylgi, z) środka kanału
# x = 183: gwinty króćca omijają otwór i kieszeń wtryskiwacza nr 4, kanał – otwór śruby głowicy nr 10; z: nad przylgą kolektorów
WOUTLET_PAD = (58.0, 56.0)                                                            # podkładka na ścianie głowicy (x, z)
WOUTLET_SCREWS = [(-20.0, -20.0), (20.0, -20.0), (20.0, 20.0), (-20.0, 20.0)]           # (x, z) względem WOUTLET_POS
# końcówka rozpylacza: rozpylacz ⌀7 przechodzi między gniazdami zaworów (ścianki ≥ 1,5 mm przy płaszczyźnie głowicy);
# przesunięta o 1,5 mm w stronę mniejszego gniazda (wydechowego) – w cylindrach 2 i 4 w przeciwną stronę niż w 1 i 3
INJ_TIP_DX, INJ_TIP_Y = 1.5, 14.0        # D: dobrane kontrolą ścianek głowicy


def INJ_TIP(xc):                                                                      # noqa: N802
    return (xc - cyl_sign(xc) * INJ_TIP_DX, INJ_TIP_Y, HEAD_Z0 - 1.5)


def inj_group_dx(xc):
    """Przesunięcie zespołu wtryskiwacza (docisk, śruba, postument) względem układu cylindra 1: 0 lub +3 mm."""
    return INJ_TIP_DX * (1 - cyl_sign(xc))


GLOW_TIP_DX, GLOW_TIP_Y = 0.0, -19.0     # D: świeca w osi cylindra (symetrycznie względem obu gniazd zaworów)


def GLOW_TIP(xc):                                                                     # noqa: N802
    return (xc + GLOW_TIP_DX, GLOW_TIP_Y, HEAD_Z0 - 2.0)


def inj_point(xc, t):
    """Punkt na osi wtryskiwacza w odległości t od końcówki (oś pochylona o INJ_TILT w stronę +Y)."""
    x, y, z = INJ_TIP(xc)
    return (x, y + t * math.sin(INJ_TILT), z + t * math.cos(INJ_TILT))


def glow_point(xc, t):
    x, y, z = GLOW_TIP(xc)
    return (x, y - t * math.sin(GLOW_TILT), z + t * math.cos(GLOW_TILT))


def tensioner_pos(phi_deg):
    """Środek rolki napinacza dla kąta wahacza phi (od osi +Y wokół osi obrotu)."""
    a = math.radians(phi_deg)
    return (TENS_PIVOT[0] + TENS_ARM * math.cos(a), TENS_PIVOT[1] + TENS_ARM * math.sin(a))


# ----------------------------------------------------------------------------------------------
# Osłony rozrządu i nadlewy pod ich śruby (rozmieszczenie D; liczby śrub – katalog, B)
# Obrys osłon przednich = otoczka kół/rolek/napinacza z luzem; zaczepy zewnętrzne leżą 8,5 mm poza obrysem.
# ----------------------------------------------------------------------------------------------
TIMING_BOSS_X = BLOCK_X0 - 24.0                    # −248: czoła nadlewów osi napinacza, śruby blokującej i rolki
FCOVER_INNER_X = (BLOCK_X0 - 23.5, BLOCK_X0 - 21.0)  # (−247,5; −245): płyty osłon wewnętrznych (na nadlewach)
FCOVER_LUG_FACE = BLOCK_X0 - 25.0                  # −249: czoła nadlewów pod zaczepy zewnętrzne osłon
FCOVER_SKIRT_X = -250.5                            # krawędź tylna ścianek osłon zewnętrznych (uszczelka do −247,5)
FCOVER_LOWER_FRONT = DAMPER_X1 + 4.0               # −292: przednia powierzchnia osłony dolnej
FCOVER_UPPER_FRONT = -316.0                        # przednia powierzchnia osłony górnej (przed tłumikiem koła wałka)
FCOVER_SPLIT_Z = 248.0                             # podział osłony górnej i dolnej
FCOVER_T = 2.5
FCOVER_UPPER_LUGS = [(-85.5, 270.0), (-85.0, 345.0)]                      # FS106205L ×2 (zaczepy na czole głowicy)
FCOVER_UPPER_TOWERS = [(68.0, 290.0), (0.0, 280.0)]                       # FS106205L ×2 – kominki w osłonie
FCOVER_LOWER_TOWERS = [(5.0, 150.0), (-55.0, 200.0), (45.0, 108.0)]       # FB106065L M6×30 ×3 (do bloku)
FCOVER_LOWER_LUGS = [(53.1 * math.cos(math.radians(a)), 53.1 * math.sin(math.radians(a))) for a in (190.0, 240.0, 300.0)]  # FS106205L ×3 (pompa oleju)
FCOVER_INNER_UPPER_SCREWS = [(-60.0, 262.0), (40.0, 262.0), (-66.0, 330.0), (62.0, 335.0), (0.0, 300.0)]   # FS106201PL ×5
FCOVER_INNER_LOWER_SCREWS = [(-67.0, 215.0), (25.0, 112.0)]                                             # FS106201PL ×2
FCOVER_INNER_PLUG = (-40.0, 318.0)                 # EYB10009L – zaślepka w osłonie wewnętrznej górnej
FCOVER_OUTER_PLUG = TENS_LOCK                      # LGY100030L – zaślepka w osłonie zewnętrznej (dostęp do śruby blokującej)
RCOVER_INNER_X = (BLOCK_X1 + 4.0, BLOCK_X1 + 6.5)  # 228 … 230,5: płyta tylnej osłony wewnętrznej
RCOVER_LUG_FACE = BLOCK_X1 + 8.0                   # 232: czoła nadlewów pod zaczepy osłony tylnej zewnętrznej
RCOVER_BACK_X = BLOCK_X1 + 38.0                    # 262: wewnętrzna powierzchnia ściany tylnej osłony zewnętrznej
RCOVER_SKIRT_X = BLOCK_X1 + 9.5                    # 233,5: krawędź ścianek osłony zewnętrznej (uszczelka do 230,5)
RCOVER_LUGS = [(56.7, 337.7), (28.6, 250.8), (-54.4, 179.7), (-160.7, 117.0), (-218.5, 203.5)]   # FS106205L ×5 (zaczepy)
RCOVER_TOWERS = [(-70.0, 296.0)]         # FS106205L ×1 – kominek wewnątrz pętli paska (górny róg osłony od strony pompy
                                         # nie ma pod sobą materiału głowicy: korpus głowicy |y| ≤ 92 tylko do z = CAM_Z)
RCOVER_INNER_SCREWS = [(20.0, 330.0), (-80.0, 262.0)]                                                   # FS106127ML ×2
RTENS_BOSS_X = BLOCK_X1 + 20.0                     # 244: czoło nadlewu śruby napinacza tylnego
STARTER_BOLTS = [(-40.0, 111.0), (-84.0, 82.0)]   # FB112191L M12×95 – w tylnej ścianie bloku – D


def front_cover_circles(margin=0.0):
    """Okręgi (y, z, r) wyznaczające obrys osłon przednich (otoczka wypukła)."""
    ty, tz = tensioner_pos(TENS_PHI_NOM)
    return [(0.0, 0.0, 44.6 + margin), (0.0, CAM_Z, 75.7 + margin), (ty, tz, 39.0 + margin),
            (IDLER_POS[0], IDLER_POS[1], 37.0 + margin), (TENS_PIVOT[0], TENS_PIVOT[1], 21.0 + margin),
            (TENS_LOCK[0], TENS_LOCK[1], 23.5 + margin)]


def rear_cover_circles(margin=0.0):
    a = math.radians(RTENS_PSI_NOM)
    c = (RTENS_BOLT[0] + RTENS_ECC * math.cos(a), RTENS_BOLT[1] + RTENS_ECC * math.sin(a))
    return [(0.0, CAM_Z, 54.5 + margin), (PUMP_AXIS[0], PUMP_AXIS[1], 54.5 + margin), (c[0], c[1], 34.0 + margin),
            (RTENS_BOLT[0], RTENS_BOLT[1], 14.0 + margin)]


# ---- Nadlewy pod mocowania osłon/napinaczy (długości wkręcenia sprawdzone dla śrub z katalogu; położenia D) ----
TAP_M6_INNER = 19.0        # FS106201PL M6×20: oparcie łba na płycie osłony wewn. (x −247,5) → koniec −227,5
TAP_M6_LUG = 14.0          # FS106205L M6×20 w zaczepie: oparcie −257 → koniec −237 (wkręcenie 12)
TAP_M6_TOWER_BLOCK = 26.0  # FB106065L M6×30 w kominku: oparcie −251 → koniec −221 (wkręcenie 24)
TAP_M6_TOWER_HEAD = 19.0   # FS106205L M6×20 w kominku: oparcie −251 → koniec −231
TAP_M10_PIVOT = 18.0       # FS110306 M10×30: oparcie −264,5 → koniec −234,5 (wkręcenie 13,5)
TAP_M10_LOCK = 32.0        # FC110087ML M10×40: oparcie −258,5 → koniec −218,5 (wkręcenie 29,5)
TAP_M10_STUD = 22.0        # LXJ100010: koniec wkręcany 20 mm
TAP_M6_RLUG = 14.0         # FS106205L M6×20 (tył): oparcie 240 → koniec 220 (wkręcenie 12)
TAP_M6_RINNER = 12.0       # FS106127ML M6×12: oparcie 230,5 → koniec 218,5 (wkręcenie 9,5)
TAP_M6_RTOWER = 17.0       # FS106205L M6×20: oparcie 234 → koniec 214 (wkręcenie 14)
TAP_M10_RTENS = 16.0       # SS110201E M10×20: oparcie 252 → koniec 232 (wkręcenie 12)
HEAD_REAR_PLUG = (55.0, 256.0)    # DBM572L M14×1,5 + ALU1403L (katalog: „LH side” = strona skrzyni = tył) – położenie D


# ---- Wtryskiwacze: kołnierz pod docisk, docisk widełkowy, postument śruby (D) ----
INJ_BOSS_T = 145.0          # koniec nadlewu wtryskiwacza w głowicy (odległość od końcówki wzdłuż osi)
INJ_COLLAR_T = (146.5, 150.5)   # kołnierz oprawy (⌀26) – górna powierzchnia = styk docisku
INJ_INLET_T = 172.0         # oś króćca przewodu wtryskowego (⟂ osi wtryskiwacza, kierunek +X; nad łbami śrub głowicy)
INJ_TOP_T = 180.0           # wierzch oprawy wtryskiwacza
INJ_PEDESTAL_Z = 371.0      # czoło postumentu śruby i stopki docisku (półka głowicy CAM_Z + 3,05)
INJ_CLAMP_DX = -24.0        # śruba docisku: x = xc − 24 (między widłami a kolumną śruby głowicy xc − 46,5)
INJ_HEEL_DX = -31.0         # stopka docisku: x = xc − 33 … xc − 29
INJ_PED_X = (-34.0, -19.5)  # zakres X postumentu względem osi cylindra
INJ_CLAMP_Y = 71.4          # = 62,4 + (INJ_TIP_Y − 5): docisk przesuwa się razem z wtryskiwaczem


def inj_clamp_screw(xc):
    """Punkt osi śruby docisku na czole postumentu."""
    return (xc + inj_group_dx(xc) + INJ_CLAMP_DX, INJ_CLAMP_Y, INJ_PEDESTAL_Z)
