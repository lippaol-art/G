"""
Układ silnika L-Series (20T2N): parametry, wymiary pochodne i WSPÓLNE współrzędne interfejsów
(otwory, osie, płaszczyzny montażowe) – z nich korzystają zarówno bryły części, jak i rozmieszczenie złączy,
dzięki czemu śruby trafiają dokładnie w otwory.

Układ współrzędnych silnika [mm]: X – oś wału (−X przód silnika/pasek rozrządu = prawa strona pojazdu, +X koło
zamachowe/skrzynia = lewa strona), Z – oś cylindrów (w górę), Y – poprzecznie: +Y = tył pojazdu (oba kolektory,
turbosprężarka), −Y = przód pojazdu (wtryskiwacze, świece żarowe, pompa wtryskowa, wylot cieczy, pompa cieczy) – C
(rysunki JLR LB0011 i LB0108, uszczelka kolektorów LKJ100790, zdjęcie komory silnika właściciela, wpisy LandyZone).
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
S = v("bore_spacing")                              # C (pomiar ze zdjęć uszczelek pod głowicę)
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
HEAD_BOLT_SEAT_Z = HEAD_Z0 + v("head_bolt_seat_h")  # gniazda śrub głowicy: płaszczyzna podziału głowica/nośnik (rys. LB0011)
assert abs(HEAD_BOLT_SEAT_Z - CAM_Z) < 1e-6, "śruby głowicy opierają się w płaszczyźnie osi wałka (CAM_Z)"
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
HEAD_HW = v("head_width") / 2.0                    # 76: połowa szerokości głowicy = obrys uszczelki (pomiar – C)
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
WP_BOLTS = [(-205.0, 120.0), (-200.0, 210.0), (-140.0, 208.0)]   # (x, z) śrub M8 obudowa → blok (oś +Y), poza obrysem komory – D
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
HEAD_BOLT_Y = 51.4                                 # C: środki otworów ⌀14 uszczelki (∓185,5; −51,4) – pomiar ze zdjęcia
HEAD_BOLTS = [(x, y) for x in MAIN_X for y in (-HEAD_BOLT_Y, HEAD_BOLT_Y)]          # 10 (B: liczba)
HEAD_DOWELS = [(MAIN_X[0], -HEAD_BOLT_Y), (MAIN_X[4], -HEAD_BOLT_Y)]   # pierścienie ustalające LYU100350L w okrągłych otworach
                                                   # ⌀14 uszczelki na obu końcach rzędu −Y (pozostałe otwory śrub są większe) – C/D
HEAD_OIL_FEED = (-199.2, 6.2)          # (x, y) otwór ⌀8 na przednim końcu uszczelki – C; przyjęty jako zasilanie oleju głowicy (D)

# ---- Uszczelka pod głowicę LVB100920: otwory i obrys zmierzone na zdjęciu (±1…2 mm), położenia uśrednione z 3 uszczelek ----
HG_OUTLINE = [(-210, -66), (-136, -66), (-132, -75.5), (-48, -75.5), (-44, -66), (-22, -66), (-18, -75.5), (18, -75.5), (22, -66),
              (71, -66), (75, -75.5), (124, -75.5), (128, -66), (210, -66), (210, 76), (153, 76), (149, 66.5), (120, 66.5),
              (116, 76.5), (74, 76.5), (70, 66.5), (24, 66.5), (20, 76.5), (-20, 76.5), (-24, 66.5), (-70, 66.5), (-74, 76.5),
              (-116, 76.5), (-120, 66.5), (-149, 66.5), (-153, 76), (-210, 76)]
HG_BORE_D = 85.5                                   # B/C: Ajusa 10101510
HG_FRONT_X = (-93.0, 0.0, 93.0)                    # otwory „grzybkowe” 39 × 17 + gardziel r 8,2 wokół śruby
HG_FRONT_OPEN = (39.0, 17.0, -64.0)                # szer. (x), wys. (y), środek y – strona −Y
HG_REAR_OPEN = (40.0, 18.0, 65.3)                  # j.w. – strona +Y
HG_BOLT_R = 8.2                                    # gardziel wokół śruby głowicy
HG_CORNER = [(168.0, 60.0), (171.5, 72.5), (200.5, 72.5), (204.0, 68.0), (204.0, 36.0), (200.5, 33.6), (188.5, 34.5)]   # +X; −X: odbicie
HG_HOLES = [(-125.0, -51.5, 4.0), (-29.0, -51.5, 4.0), (61.4, -51.9, 4.0), (124.4, -51.8, 4.0), (167.5, -55.1, 5.0)]   # woda (⌀4–5)
HG_SLOTS = [(-159.0, 50.5, 10.5, 7.0), (-114.7, 48.8, 13.5, 7.5), (-70.0, 49.4, 20.5, 8.0), (-28.0, 50.7, 14.0, 7.5),
            (27.6, 50.7, 14.0, 7.5), (69.5, 49.3, 20.5, 8.0), (116.6, 49.4, 21.7, 8.0), (157.8, 50.7, 15.5, 8.0)]   # woda: fasolki
HG_REAR_HOLE = (197.2, 20.2, 8.6)                  # otwór na tylnym końcu – przeznaczenie nieznane (tylko w uszczelce)
HG_ID_HOLES = [(-60.2, -71.6), (-67.3, -71.6)]     # 2 otwory identyfikacyjne ⌀4,7 = 1,20 mm (katalog – B)
HG_RIVETS = [(-129.2, -69.6), (120.3, -69.7), (-159.1, 72.0), (159.0, 72.7)]   # ⌀5: nity/ustalenia uszczelki (C – funkcja D)
# Spływy oleju z głowicy: w obrębie otworów uszczelki przy śrubach (interpretacja otworów – D): 2 × ⌀8 przy śrubach −Y nr 2–4,
# po 1 × ⌀8 w narożnych otworach strony +Y
DRAIN_D = 8.0
DRAINS_F = [(x + s * 15.2, -62.0) for x in HG_FRONT_X for s in (-1, 1)]
DRAINS_R = [(-198.5, 58.0), (198.5, 58.0)]


def hg_slot(x, y, length, width):
    """Fasolka wody uszczelki: osie półokręgów i promień; oś fasolki styczna do okręgu wokół najbliższego cylindra."""
    xc = min(XC, key=lambda c: abs(c - x))
    n = math.hypot(x - xc, y)
    tx, ty = -y / n, (x - xc) / n
    h = (length - width) / 2.0
    return (x - tx * h, y - ty * h), (x + tx * h, y + ty * h), width / 2.0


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
# ---- Pokrywa wałka: otwory i krawędzie zmierzone na 2 zdjęciach uszczelki LVP100400 (zgodność ok. 1 mm; skala z rozstawu
# otworów nad łożyskami = 93 mm) – C. Położenie wzdłuż X – D: uszczelka przesunięta tak, by jej 4 półokrągłe wycięcia
# (R ≈ 14, środki co 93 mm) leżały w osiach cylindrów – wtryskiwacz między zaworami, także w cylindrach o odbitym układzie. ----
CC_DX = -3.8                                       # przesunięcie: pomiar (środkowy otwór w x = 0) → układ silnika
CAMCOVER_BOLTS_F = [(x + CC_DX, -52.9) for x in (-213.5, -158.8, -68.0, 24.6, 117.5, 222.6)]
CAMCOVER_BOLTS_R = [(x + CC_DX, 45.2) for x in (-213.1, -155.4, -64.6, 28.7, 122.5, 225.5)]
CAMCOVER_BOLTS = CAMCOVER_BOLTS_F + CAMCOVER_BOLTS_R   # 12 (B: liczba)
CAMCOVER_EDGE = (-216.5 + CC_DX, 228.5 + CC_DX, -48.5, 48.0)   # krawędzie (x0, x1, y0, y1)
CAMCOVER_EAR_R = 8.0
CC_FILLER = (-140.5 + CC_DX, -3.0)                 # oś wlewu oleju (otwór uszczelki ⌀36,7)
CC_FILLER_D = 36.7
CC_GASKET_HOLES = [(x + CC_DX, y) for y in (-33.5, 33.5) for x in (-176.3, -92.5, 0.0, 93.2, 186.4)] + \
                  [(-201.7 + CC_DX, -16.4), (212.0 + CC_DX, -17.1)]            # 12 × ⌀15,2: przelot par i oleju do pokrywy (D)
CC_GASKET_T = 3.0                                  # grubość uszczelki płytowej – D
CC_RECESS_R, CC_RECESS_Y = 14.0, -56.8             # wycięcia na wtryskiwacze (C)
CC_BOLT_SEAT = HEAD_TOP + CC_GASKET_T + 7.0        # oparcie łbów FB106105L (M6×50): ucha pokrywy 7 mm → koniec z 368,95
CC_EAR_LOW = 10.5                                  # wysokość niskich uszu gwintowanych nośnika po stronie −Y (LB0011: u dołu ściany – C)
CAM_JOURNAL_W = 18.0
CAM_TUNNEL_HW = 28.0                               # krzywki zataczają r 26,5
CARRIER_IN = 43.0                                  # wewnętrzna powierzchnia ścianek nośnika wałka (|y|) – D
GUIDE_Z0, GUIDE_Z1 = 253.0, SPRING_SEAT_Z + 11.0
CARRIER_BOLT_Y = 33.5                              # 10 otworów ⌀15,2 uszczelki pokrywy leży nad końcami mostków łożysk przy
                                                   # y ±33,5 (pomiar – C); przyjęte jako oś śrub FB106075L i 2 kołków (D)
CARRIER_BOLTS = [(MAIN_X[k], s * CARRIER_BOLT_Y) for k in (0, 1, 3, 4) for s in (-1, 1)]       # 8 (B: liczba) – układ D
CARRIER_DOWELS = [(MAIN_X[2], CARRIER_BOLT_Y), (MAIN_X[2], -CARRIER_BOLT_Y)]
# (y, z) na czole bloku; liczba i rozmiary – katalog (B), rozmieszczenie – D
OILPUMP_BOLTS_M6 = [(-84.0, 34.0), (-84.0, -22.0), (-56.0, -60.0), (-20.0, -62.0), (56.0, -60.0), (84.0, -22.0), (84.0, 34.0)]
# (−20, −62): poza osią, bo w osi (x −217, y 0) wchodzi od dołu gwint przedniej środkowej śruby miski – D
OILPUMP_BOLT_M6X40 = (-40.0, 72.0)
OILPUMP_BOLT_M10 = (40.0, 72.0)
OILPUMP_DOWELS = [(76.0, 60.0), (-76.0, 60.0)]                                       # RH (+Y), LH (−Y) – D
REARSEAL_R = 64.0
REARSEAL_SCREWS = [(REARSEAL_R * math.cos(math.radians(a)), REARSEAL_R * math.sin(math.radians(a))) for a in (-54, 18, 90, 162, 234)]   # bez śruby na dole – D
FLYWHEEL_BOLT_PCD = 66.0   # D: śruby (gwintowane do r = 37,5) nie mogą przebić bieżni uszczelniacza tylnego ⌀80 (min. ścianka 2,5 mm)
FLYWHEEL_BOLTS = [(FLYWHEEL_BOLT_PCD / 2 * math.cos(math.radians(30 + 60 * k)), FLYWHEEL_BOLT_PCD / 2 * math.sin(math.radians(30 + 60 * k)))
                  for k in range(6)]
FLYWHEEL_DOWEL = (FLYWHEEL_BOLT_PCD / 2, 0.0)     # kołek 12H1301L na okręgu śrub, między śrubami 1 i 6 (D)
CLUTCH_DOWELS = [(108.0 * math.cos(math.radians(90 + 120 * k)), 108.0 * math.sin(math.radians(90 + 120 * k))) for k in range(3)]
CAMGEAR_DAMPER_SCREWS = [(25.0 * math.cos(math.radians(90 + 120 * k)), 25.0 * math.sin(math.radians(90 + 120 * k))) for k in range(3)]
RHUB_SCREWS = [(24.0 * math.cos(math.radians(45 + 90 * k)), 24.0 * math.sin(math.radians(45 + 90 * k))) for k in range(4)]
# ----------------------------------------------------------------------------------------------
# Kanały i kolektory. Oba kolektory po JEDNEJ stronie głowicy (+Y): wspólna uszczelka dolotu i wydechu LKJ100790
# (katalog Rimmer: ta sama uszczelka w sekcjach „inlet” i „exhaust manifold” – C) z 8 oknami w rzędzie (zdjęcie sprzedawcy
# i rysunek JLR LB0108: małe–duże–duże–małe–małe–duże–duże–małe); rysunek JLR LB0011: na ścianie −Y głowicy brak kanałów – C.
# Kolejność zaworów wzdłuż głowicy W-D-D-W-W-D-D-W (wydech skrajnie i w środku): cylindry 2 i 4 są lustrzanym odbiciem
# cylindrów 1 i 3 (CYL_SIGN). Mocowania wg otworów uszczelki: krawędź górna – 4 szpilki wydechu obok okien W, krawędź dolna –
# 6 mocowań dolotu pod parami okien D-D i 2 uszy na dolnych narożach; okna wydechu ok. 10–13 mm niżej niż dolotu – C (rysunek
# i zdjęcie zgodne). Wysokości, średnice i rozstawy – D (odczyt ±5…10 mm, kontrola ścianek głowicy).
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
PORT_Z = {"IN": HEAD_Z0 + 48.0, "EX": HEAD_Z0 + 35.0}   # wysokość osi wylotu: wydech 13 mm niżej (zdjęcie uszczelki – D)
MANIFOLD_TAP_Z = (HEAD_Z0 + 16.0, HEAD_Z0 + 62.0)       # wysokość dolnego i górnego rzędu gwintów M8 – D
PORT_MOUTH = {"IN": (34.0, 27.0, 9.0), "EX": (29.0, 21.0, 7.0)}  # wylot w ścianie: szer. (x), wys. (z), promień naroży – D
MANIFOLD_Y = HEAD_HW + 2.0                # przylga kolektorów na głowicy (y)
MANIFOLD_GASKET_T = 1.5                  # grubość uszczelki LKJ100790 – D
MANIFOLD_SEAT_T = 14.0                   # grubość obu kolektorów w miejscu tulejek LKS100150L (wspólna płaszczyzna oparcia) – D
MANIFOLD_FACE = (-214.0, 214.0, HEAD_Z0 + 7.5, HEAD_Z0 + 73.5)  # obrobiona przylga kolektorów na ścianie +Y (x0, x1, z0, z1)
MANIFOLD_TAP = 16.0                      # głębokość gwintu M8 w głowicy – D
# 12 mocowań (katalog Rimmer, C: dolot – 4 śruby FT108301ML + 2 szpilki TE108101L z nakrętkami FN108046; wydech –
# 4 szpilki TE108101L z nakrętkami FN108046 i tulejkami LKS100150L + 2 śruby FT108301ML)
EXH_STUDS = [(xc - cyl_sign(xc) * 7.5, MANIFOLD_TAP_Z[1]) for xc in XC]
EXH_SCREWS = [(-200.0, MANIFOLD_TAP_Z[0]), (200.0, MANIFOLD_TAP_Z[0])]
INL_SCREWS = [(x, MANIFOLD_TAP_Z[0]) for x in (-110.0, -55.0, 55.0, 110.0)]
INL_STUDS = [(x, MANIFOLD_TAP_Z[0]) for x in (-81.0, 81.0)]

# ----------------------------------------------------------------------------------------------
# Przód głowicy (−Y): wtryskiwacze, świece, wylot cieczy, ucho. Rysunek JLR LB0011 (topologia – C), wymiary – D.
# ----------------------------------------------------------------------------------------------
INJ_SIDE = -1                            # wtryskiwacze i świece pochylone ku −Y
INJ_DX, INJ_TIP_Y = 0.0, -20.0           # w osi cylindra (patrz CC_DX); y końcówki – D (ścianka 4,5 mm między otworem
                                         # rozpylacza a gniazdem zaworu dolotowego)
INJ_WASHER_T = 2.0                       # podkładka ERR4621 (D)
INJ_SEAT_T = 20.0                        # dno gniazda podkładki (odległość od końcówki wzdłuż osi) – D
INJ_NUT_T = 57.0                         # koniec nakrętki rozpylacza ⌀17
INJ_PAD_T = 100.0                        # skośna podstawa docisku na głowicy (⟂ osi wtryskiwacza)
INJ_NOTCH_T = (103.0, 116.0)             # wybranie wtryskiwacza pod widły docisku (rysunek JLR LB0141: t ≈ 101–117)
INJ_LEAK_T = 135.0                       # oś bocznego przelewu (LB0141: t ≈ 135–140)
INJ_TOP_T = 170.0                        # koniec gwintu M12 × 1,5 przyłącza (osiowo u góry – LB0141)
INJ_CLAMP_OUT = 22.0                     # śruba docisku FT108255L: odległość od osi wtryskiwacza na zewnątrz (−Y)
INJ_CLAMP_T = 8.0                        # grubość docisku MUX100060L
INJ_POCKET_R = 11.5                      # wybranie ściany głowicy nad podstawą, współosiowe z wtryskiwaczem
INJ_GROOVE_R = 14.0                      # wybranie nośnika i pokrywy (uszczelka: R ≈ 14 – C)


def INJ_TIP(xc):                                                                      # noqa: N802
    return (xc + INJ_DX, INJ_TIP_Y, HEAD_Z0 - 1.5)


GLOW_TIP_DX, GLOW_TIP_Y = -6.5, -26.0    # D: ścianki ≥ 3 mm do gniazda zaworu dolotowego i do otworu wtryskiwacza


def GLOW_TIP(xc):                                                                     # noqa: N802
    return (xc + GLOW_TIP_DX, GLOW_TIP_Y, HEAD_Z0 - 2.0)


PISTON_BOWL_POS = (0.0, -10.0)           # środek komory w tłoku względem osi cylindra: przesunięta ku wtryskiwaczowi – D
                                         # (końcówki wtryskiwacza i świecy mieszczą się w świetle komory ⌀39)


def inj_point(xc, t, out=0.0, dx=0.0):
    """Punkt układu wtryskiwacza: t – odległość od końcówki wzdłuż osi, out – odsunięcie ⟂ osi na zewnątrz silnika."""
    x, y, z = INJ_TIP(xc)
    s, c = math.sin(INJ_TILT), math.cos(INJ_TILT)
    return (x + dx, y + INJ_SIDE * (t * s + out * c), z + t * c - out * s)


def glow_point(xc, t):
    x, y, z = GLOW_TIP(xc)
    return (x, y + INJ_SIDE * t * math.sin(GLOW_TILT), z + t * math.cos(GLOW_TILT))


# Króciec wylotu cieczy PEQ100710L: skrzynka na ścianie −Y przy końcu od rozrządu, prostokątny otwór ze ściętymi narożami
# i 4 otwory M8 (LB0011; zdjęcie części u sprzedawcy), króciec węża skierowany w +X (LL0066) – C. Wymiary – D. Rysunek LB0011
# pokazuje głowicę z 3 świecami (do nr silnika 17N000186): skrzynka zachodzi tam na miejsce świecy cylindra 1. Dla wersji z
# 4 świecami (nasz silnik) skrzynka jest tu zwężona do x ≤ −153, by świeca nr 1 mogła przejść – D.
WOUT_BOX = (BLOCK_X0, -152.5, HEAD_Z0 + 19.5, HEAD_Z0 + 81.5)                           # (x0, x1, z0, z1)
WOUT_FACE = -(HEAD_HW + 2.0)                                                          # przylga króćca (y)
WOUTLET_POS = (-188.0, WOUT_FACE, HEAD_Z0 + 50.5)                                      # (x, y przylgi, z) środka otworu
WOUTLET_SCREWS = [(-28.0, 23.0), (28.0, 23.0), (24.5, -22.0), (-19.0, -22.0)]          # (x, z) względem WOUTLET_POS
WOUT_OPEN = [(-20.0, 8.0), (-12.0, 17.0), (19.0, 17.0), (19.0, -16.0), (-9.0, -16.0), (-20.0, -7.0)]   # otwór (x, z) – naroża od strony czoła ścięte
# Ucho do podnoszenia ERR5726L: blok na wysokości płaszczyzny górnej głowicy, nad skrzynką wylotu; 2 śruby SH108161P (M8×16) od przodu
LIFT_BLOCK = (BLOCK_X0, -160.0, -82.0, CAM_Z - 21.0)                                    # (x0, x1, y przylgi, z spodu)
LIFT_BOLTS = [(-213.5, CAM_Z - 10.5), (-170.5, CAM_Z - 10.5)]                           # (x, z)
DIP_BRACKET = (MAIN_X[1], -(HEAD_HW + 3.0), HEAD_Z0 + 40.0)   # (x, y czoła, z) nadlew M8 wspornika rurki bagnetu na kolumnie śruby
                                                             # głowicy nr 2 strony −Y – D
HEAD_GALLERY_PLUG = (0.0, HEAD_Z0 + 26.0)    # DBM572L M14×1,5 + ALU1403L: ściana −Y przy środkowej śrubie głowicy (LB0011 – C)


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
FCOVER_UPPER_LUGS = [(-85.5, 270.0), (-85.1, 331.0)]                      # FS106205L ×2 (zaczepy na uszach czoła głowicy)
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
RCOVER_LUGS = [(56.7, 337.7), (29.8, 250.4), (-54.4, 179.7), (-160.7, 117.0), (-218.5, 203.5)]   # FS106205L ×5 (zaczepy)
RCOVER_TOWERS = [(-70.0, 296.0)]         # FS106205L ×1 – kominek wewnątrz pętli paska (górny róg osłony od strony pompy
                                         # nie ma pod sobą materiału głowicy: |y| ≤ 76)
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
