"""
Układ chłodzenia – części silnika (D, chyba że zaznaczono inaczej).

Króciec wylotu cieczy PEQ100710L z uszczelką PES100130L i 4 śrubami FS108207L (M8×20, dekoder numeru – C) na podkładce
głowicy (E.WOUTLET_POS: ściana boczna +Y nad przylgą kolektorów, przy tylnym końcu). Rysunek JLR głowicy (LB0012A) pokazuje
prostokątną przylgę z 4 otworami na ścianie bocznej przy końcu głowicy, a rysunek LB0041 – kolanko przy tylnym narożu
strony kolektorów z króćcem węża skierowanym do tyłu (+X) – odczyt rysunków C/D. Kształt wg zdjęcia sprzedawcy części
(kołnierz z 4 otworami w narożach i uszczelką profilową wokół kanału, korpus skrzynkowy, boczny króciec węża, 3 nadlewy
gwintowane na górze) – proporcje odczytane ze zdjęcia, wymiary D.

Bryły budowane od razu w układzie silnika (instancja w punkcie 0): X – oś wału (+X koło zamachowe), Z – w górę,
+Y – strona kolektorów.
"""
from __future__ import annotations

import math

import cadquery as cq

import cadlib as L
import engine_layout as E

Vec = cq.Vector

WO_X, _WO_Y, WO_Z = E.WOUTLET_POS
WO_FACE = E.HEAD_HW + 2.0            # przylga podkładki głowicy (y) – podkładka na ścianie głowicy HEAD_HW … HEAD_HW + 2
WO_FLANGE_T = 9.0
WO_FLANGE = (54.0, 56.0, 9.0)        # szerokość (x), wysokość (z), promień naroży
WO_BODY = (32.0, 32.0, 12.0)         # przekrój korpusu (x, z, r): naroża omijają łby M8 (⌀17,9) o 1,7 mm
WO_BODY_DEPTH = 40.0                 # korpus od tylnej powierzchni kołnierza wzdłuż +Y
WO_PORT = (26.0, 26.0, 9.0)          # kanał wewnętrzny (ścianka 3 mm)
WO_SPIGOT = (34.0, 28.0, 38.0)       # króciec węża: ⌀ zewn., ⌀ wewn., wysięg od ściany korpusu
WO_SPIGOT_DIR = 1.0                  # króciec węża skierowany do tyłu (+X) – rysunek JLR LB0041 (C/D)
WO_BEAD = (37.0, 3.0, 6.0)           # zgrubienie zabezpieczające wąż: ⌀, szerokość, odległość od końca
WO_BOSS_Y = tuple(WO_FACE + WO_FLANGE_T + dy for dy in (7.0, 20.0, 33.0))   # 3 nadlewy gwintowane na górze korpusu (y) –
                                                                         # liczba wg zdjęcia, położenie D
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
    d = WO_SPIGOT_DIR
    xs0 = WO_X + d * (bx / 2.0 - 2.0)                                # nasada króćca przy ścianie korpusu
    xs1 = xs0 + d * (sl + 2.0)                                       # koniec króćca
    spig = L.cyl_between((xs0, ym, WO_Z), (xs1, ym, WO_Z), so)
    bd, bw, boff = WO_BEAD
    xb = xs1 - d * boff
    bead = L.cyl_between((xb, ym, WO_Z), (xb + d * bw, ym, WO_Z), bd)
    bosses = [L.cyl("Z", WO_BOSS[0], WO_BOSS[1] + 3.0, (WO_X, y, WO_Z + bz / 2.0 - 3.0)) for y in WO_BOSS_Y]
    rib = L.xz_prism(L.rect(WO_X + d * (bx / 2.0 + 4.0), WO_Z, 10.0, 4.0), y1 - 0.5, ym)    # żebro kołnierz–króciec
    out = L.fuse(flange, body, spig, bead, *bosses, rib)
    px, pz, pr = WO_PORT
    cuts = [L.xz_prism(L.rect(WO_X, WO_Z, px, pz, pr), y0 - 1.0, y2 - 3.0),                    # kanał
            L.cyl_between((WO_X - d * 2.0, ym, WO_Z), (xs1 + d * 1.0, ym, WO_Z), si)]                 # przelot króćca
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



# ----------------------------------------------------------------------------------------------
# Zespół pompy cieczy (skład – katalog, B; kształty pompy i pokrywy wg zdjęć w katalogu – C; wymiary i położenie – D)
# ----------------------------------------------------------------------------------------------
# Interpretacja układu (D, niepotwierdzona dokumentacją producenta): obudowa ze wspornikiem ERR6249 przykręcona do
# boku bloku; z przodu przylga pompy wspomagania (2 kołki ERR3286 – B, gwinty – D); wkład pompy PEB102420L wsunięty
# od tyłu: korpus łożyskowania z noskiem (pierścień ERR6711) przechodzącym przez ściankę czołową do sprzęgła pompy
# wspomagania, kołnierz z 5 uszami i oknami przepływu, wirnik otwarty po stronie pokrywy; pokrywa tylna PEN100440L
# z osiowym króćcem wlotu tworzy komorę wirnika; 5 śrub 4378449 (M6×25 – C) przez pokrywę i kołnierz w gwinty
# obudowy. Przepływ: króciec pokrywy → oko wirnika → okna kołnierza → komora pierścieniowa obudowy → przelot ⌀12 →
# płaszcz wodny bloku. Pierścienie D (komplet PFQ10001L): obudowa–kołnierz, kołnierz–pokrywa, przelot obudowa–blok.
WY, WZ = E.WPUMP_AXIS
WX_F, WX_R = E.WP_X_PAS, E.WP_X_REAR
WP_BODY_R = 50.0                                   # korpus obudowy
WP_FRONT_T = 18.0                                  # ścianka czołowa obudowy (gwinty pompy wspomagania)
WP_CHAMBER_R = 40.0                                # komora pierścieniowa obudowy
WP_LUG_R, WP_LUG_D = 54.0, 14.0                    # ucha śrub pokrywy: promień podziałowy, ⌀ ucha
WP_LUG_ANG = (72.0, 126.0, 180.0, 234.0, 288.0)    # kąty uszu (yz, od +Y ku +Z); strona bloku (0°) wolna
WP_LUG_L = 24.0                                    # długość nadlewów gwintowanych uszu w obudowie
WP_FLANGE_R, WP_FLANGE_T = 47.0, 6.0               # kołnierz pompy
WP_COVER_T = 4.0                                   # kołnierz pokrywy
WP_IMPELLER_D = 66.0                               # ⌀ wirnika – C: opisy zamienników w wynikach wyszukiwania (strony sklepu: HTTP 403,
                                                   # nieodczytane); inne opisy podają 85,5 mm – rozbieżność nierozstrzygnięta
WP_VANES = 7                                       # liczba łopatek wg zdjęcia w katalogu (C)
WP_PAS_BOLT_R = 38.0                               # gwinty M8 pompy wspomagania: liczba 5 – interpretacja fragmentu wpisu na forum
                                                   # z wyników wyszukiwania (strona niedostępna) – C/D; gwint i rozstaw – D
WP_PAS_BOLT_ANG = (18.0, 90.0, 162.0, 234.0, 306.0)
WP_DOWEL_ANG = (54.0, 198.0)                       # kołki ERR3286 ⌀8 (średnica i rozstaw – D)
WP_DOWEL = (8.0, 14.0, 8.0)                        # ⌀, długość, głębokość gniazda
WP_NOSE_R, WP_NOSE_BORE_R = 12.0, 12.5             # nosek pompy i przejście w ściance czołowej
WP_NOSE_X0 = WX_F - 4.0                            # czoło noska (wystaje 4 mm ponad przylgę pompy wspomagania)
WP_ORING = (-206.5, -203.5, 10.2)                  # rowek ERR6711 na nosku: x0, x1, promień dna
WP_GROOVE = (42.0, 44.4, 1.6)                      # rowki pierścieni D czołowych: r wewn., r zewn., głębokość
WP_PLATE = (-215.0, -176.0, 108.0, 216.0, -100.0)  # płyta wspornika: x0, x1, z0, z1, y tylnej powierzchni
WP_PORT_GROOVE = (7.6, 10.0, 1.6)
X_FL0, X_FL1 = WX_R, WX_R + WP_FLANGE_T            # kołnierz pompy: −150 … −144
X_CV1 = X_FL1 + WP_COVER_T                         # tylna powierzchnia kołnierza pokrywy: −140
WP_SPIGOT_END = -104.0


def _wyz(r, a):
    a = math.radians(a)
    return (WY + r * math.cos(a), WZ + r * math.sin(a))


def _ax(shape):
    """Bryła obrotowa zbudowana na osi X w (0, 0) → oś pompy."""
    return shape.translate(Vec(0, WY, WZ))


def _flange_outline():
    """Obrys „wielokątnego” kołnierza: koło ⌀94 i 5 uszu ⌀14 (otoczka)."""
    return L.circle_hull([(WY, WZ, WP_FLANGE_R)] + [(*_wyz(WP_LUG_R, a), WP_LUG_D / 2.0) for a in WP_LUG_ANG])


def _face_groove(x_face, into, r_in, r_out, depth):
    """Narzędzie rowka czołowego (pierścień) od powierzchni x_face w głąb materiału (into = ±1)."""
    x0 = x_face if into > 0 else x_face - depth
    return _ax(L.cut(L.cyl("X", 2 * r_out, depth + 0.01, (x0 - (0.005 if into > 0 else 0.0), 0, 0)),
                     L.cyl("X", 2 * r_in, depth + 2.0, (x0 - 1.0, 0, 0))))


def wp_housing():
    """ERR6249 – obudowa ze wspornikiem pompy cieczy (wersja z klimatyzacją), odlew aluminiowy. Część wspornikowa
    pod osprzęt (kształt nieznany) – niezamodelowana; płyta mocująca z 3 otworami M8 i przelot do bloku – D."""
    body = L.cyl("X", 2 * WP_BODY_R, WX_R - WX_F, (WX_F, WY, WZ))
    lugs = [L.cyl("X", WP_LUG_D, WP_LUG_L, (WX_R - WP_LUG_L, *_wyz(WP_LUG_R, a))) for a in WP_LUG_ANG]
    lugs = [L.try_chamfer(g, "<X", 1.5) for g in lugs]
    x0, x1, z0, z1, yb = WP_PLATE
    plate = L.xz_prism(L.rect((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, 8.0), yb, E.WP_PAD_FACE)
    px, pz = E.WP_PORT
    neck = L.cyl("Y", 24.0, E.WP_PAD_FACE - (WY + 22.0), (px, WY + 22.0, pz))
    out = L.fuse(body, *lugs, plate, neck)
    cuts = [L.cyl("X", 2 * WP_CHAMBER_R, WX_R - (WX_F + WP_FRONT_T) + 1.0, (WX_F + WP_FRONT_T, WY, WZ)),   # komora
            L.cyl("X", 2 * WP_NOSE_BORE_R, WP_FRONT_T + 2.0, (WX_F - 1.0, WY, WZ)),                        # przejście noska
            L.cyl("Y", E.WP_PORT_D, E.WP_PAD_FACE + 1.0 - (WY + 16.0), (px, WY + 16.0, pz)),             # przelot do bloku
            _face_groove(WX_R, -1, *WP_GROOVE)]                                                            # rowek D (kołnierz)
    gi, go, gd = WP_PORT_GROOVE                                                                            # rowek D przelotu
    cuts.append(L.cut(L.cyl("Y", 2 * go, gd + 0.01, (px, E.WP_PAD_FACE - gd, pz)), L.cyl("Y", 2 * gi, gd + 2.0, (px, E.WP_PAD_FACE - gd - 1.0, pz))))
    for (bx, bz) in E.WP_BOLTS:                                                                            # śruby M8 – luz ⌀9
        cuts.append(L.cyl("Y", 9.0, E.WP_PAD_FACE - yb + 2.0, (bx, yb - 1.0, bz)))
    for a in WP_LUG_ANG:                                                                                   # gwinty M6 śrub pokrywy
        cuts.append(L.tapped_hole_tool(6.0, 1.0, 18.0, (WX_R, *_wyz(WP_LUG_R, a)), (-1, 0, 0)))
    for a in WP_PAS_BOLT_ANG:                                                                              # gwinty M8 pompy wspomagania
        cuts.append(L.tapped_hole_tool(8.0, 1.25, 12.0, (WX_F, *_wyz(WP_PAS_BOLT_R, a)), (1, 0, 0)))
    for a in WP_DOWEL_ANG:                                                                                 # gniazda kołków ERR3286
        cuts.append(L.hole_tool(WP_DOWEL[0], WP_DOWEL[2], (WX_F, *_wyz(WP_PAS_BOLT_R, a)), (1, 0, 0), point=False))
    return L.cut(out, *cuts)


def _vane(a0):
    """Łopatka wirnika: łuk spiralny (zagięty wstecz o 50°) w płaszczyźnie yz, grubość 2,5."""
    pin, pout = [], []
    for k in range(11):
        t = k / 10.0
        r = 10.5 + t * (WP_IMPELLER_D / 2.0 - 10.5)
        a = math.radians(a0 + 50.0 * t)
        n = (-math.sin(a), math.cos(a))
        c = (WY + r * math.cos(a), WZ + r * math.sin(a))
        pin.append((c[0] - 1.25 * n[0], c[1] - 1.25 * n[1]))
        pout.append((c[0] + 1.25 * n[0], c[1] + 1.25 * n[1]))
    return L.yz_prism(pin + pout[::-1], X_FL1 + 2.0, X_FL1 + 15.0)


def wp_pump():
    """PEB102420L – pompa cieczy (wkład): kołnierz „wielokątny” z 5 uszami i 4 oknami przepływu, korpus łożyskowania
    (miska) z noskiem ⌀24 (rowek pierścienia ERR6711, wycięcie sprzęgła z wałkiem pompy wspomagania), wirnik otwarty
    ⌀66 (C) z 7 łopatkami (liczba wg zdjęcia, C) i piastą. Łożysko, wałek i uszczelnienie czołowe – wewnątrz korpusu
    (bryła wspólna; element nierozbieralny – wymieniany w całości)."""
    flange = L.yz_prism(_flange_outline(), X_FL0, X_FL1)
    flange = L.cut(flange, *[L.cyl("X", 6.6, WP_FLANGE_T + 2.0, (X_FL0 - 1.0, *_wyz(WP_LUG_R, a))) for a in WP_LUG_ANG])
    windows = []
    for k in range(4):                                       # okna przepływu r 29…38, 4 szprychy po 14 mm
        a0 = 45.0 + 90.0 * k
        pts = [_wyz(38.0, a0 - 31.0 + 62.0 * j / 8.0) for j in range(9)] + [_wyz(29.0, a0 + 34.0 - 68.0 * j / 8.0) for j in range(9)]
        windows.append(L.yz_prism(pts, X_FL0 - 1.0, X_FL1 + 1.0))
    flange = L.cut(flange, *windows)
    body = _ax(L.revolve([(0.0, X_FL0 + 0.5), (27.0, X_FL0 + 0.5), (27.0, X_FL0 - 10.0), (22.0, X_FL0 - 25.0),
                          (22.0, -194.0), (WP_NOSE_R, -194.0), (WP_NOSE_R, WP_NOSE_X0 + 0.8),
                          (WP_NOSE_R - 0.8, WP_NOSE_X0), (0.0, WP_NOSE_X0)], axis="X"))
    ox0, ox1, orr = WP_ORING
    body = L.cut(body,
                 _ax(L.cut(L.cyl("X", 2 * WP_NOSE_R + 2.0, ox1 - ox0, (ox0, 0, 0)), L.cyl("X", 2 * orr, ox1 - ox0 + 2.0, (ox0 - 1.0, 0, 0)))),
                 L.box(WP_NOSE_X0 - 1.0, WP_NOSE_X0 + 4.0, WY - 2.0, WY + 2.0, WZ - 13.0, WZ + 13.0))   # rowek sprzęgła 4 × 4
    xa = X_FL1 + 0.5
    imp = [L.cyl("X", WP_IMPELLER_D, 2.0, (xa, WY, WZ)),                                         # tarcza
           L.cyl("X", 18.0, 12.5, (xa, WY, WZ)),                                                 # piasta
           L.cyl("X", 12.0, 1.0, (X_FL1 - 0.5, WY, WZ))]                                         # wałek (łączy z korpusem)
    env = _ax(L.revolve([(0.0, xa), (WP_IMPELLER_D / 2.0 + 0.5, xa), (WP_IMPELLER_D / 2.0 + 0.5, X_FL1 + 9.0),
                         (10.5, X_FL1 + 14.0), (0.0, X_FL1 + 14.0)], axis="X"))
    vanes = [_vane(k * 360.0 / WP_VANES + 15.0).intersect(env) for k in range(WP_VANES)]
    return L.fuse(flange, body, *imp, *vanes)


def wp_cover():
    """PEN100440L – pokrywa tylna pompy cieczy (komora wirnika): kołnierz z 5 uszami (⌀6,6) i rowkiem pierścienia D,
    kopułka z 4 żebrami, osiowy króciec wlotu ⌀38 ze zgrubieniem. Kształt wg zdjęcia w katalogu (C), wymiary D;
    dodatkowy boczny nadlew widoczny na zdjęciu – funkcja nieznana, niezamodelowany."""
    x0, x1 = X_FL1, X_CV1
    fl = L.yz_prism(_flange_outline(), x0, x1)
    dome = _ax(L.revolve([(0.0, x1 - 0.5), (44.0, x1 - 0.5), (44.0, x1 + 1.0), (40.0, x1 + 10.0), (21.0, x1 + 15.0),
                          (19.0, x1 + 16.0), (19.0, WP_SPIGOT_END + 0.8), (18.2, WP_SPIGOT_END), (0.0, WP_SPIGOT_END)], axis="X"))
    bead = _ax(L.cyl("X", 42.0, 3.0, (WP_SPIGOT_END - 9.0, 0, 0)))
    env = _ax(L.revolve([(19.5, x1 - 0.5), (46.0, x1 - 0.5), (46.0, x1 + 4.0), (42.0, x1 + 13.0), (21.0, x1 + 19.0),
                         (19.5, x1 + 19.0)], axis="X"))
    ribs = []
    for a in (45.0, 135.0, 225.0, 315.0):
        c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a))
        strip = [(WY + 18.0 * c - 1.5 * s_, WZ + 18.0 * s_ + 1.5 * c), (WY + 46.0 * c - 1.5 * s_, WZ + 46.0 * s_ + 1.5 * c),
                 (WY + 46.0 * c + 1.5 * s_, WZ + 46.0 * s_ - 1.5 * c), (WY + 18.0 * c + 1.5 * s_, WZ + 18.0 * s_ - 1.5 * c)]
        ribs.append(L.yz_prism(strip, x1 - 0.5, x1 + 20.0).intersect(env))
    out = L.fuse(fl, dome, bead, *ribs)
    cav = _ax(L.revolve([(0.0, x0 - 1.0), (40.0, x0 - 1.0), (40.0, x0 + 5.0), (36.0, x0 + 12.0), (17.0, x0 + 16.0),
                         (16.0, x0 + 17.0), (16.0, WP_SPIGOT_END - 1.0), (0.0, WP_SPIGOT_END - 1.0)], axis="X"))
    cuts = [cav, _face_groove(x0, +1, *WP_GROOVE)]
    cuts += [L.cyl("X", 6.6, WP_COVER_T + 2.0, (x0 - 1.0, *_wyz(WP_LUG_R, a))) for a in WP_LUG_ANG]
    return L.cut(out, *cuts)


def _d_section(r_in, r_out, x0, x1, round_side):
    """Przekrój pierścienia D po zaciśnięciu (r, x): płaski bok przy dnie rowka, zaokrąglone naroża po stronie
    uszczelnianej ('x1', 'x0' lub 'r_out')."""
    rr = 0.5
    if round_side == "x1":
        pts = [(r_in, x0), (r_out, x0), (r_out, x1 - rr), (r_out - rr, x1), (r_in + rr, x1), (r_in, x1 - rr)]
    elif round_side == "x0":
        pts = [(r_in, x1), (r_in, x0 + rr), (r_in + rr, x0), (r_out - rr, x0), (r_out, x0 + rr), (r_out, x1)]
    else:
        pts = [(r_in, x0), (r_out - rr, x0), (r_out, x0 + rr), (r_out, x1 - rr), (r_out - rr, x1), (r_in, x1)]
    return L.revolve(pts, axis="X")


def wp_dring_housing():
    """PFQ10001L (1/3) – pierścień D czołowy: obudowa (rowek) – kołnierz pompy."""
    gi, go, gd = WP_GROOVE
    return _ax(_d_section(gi + 0.1, go - 0.1, WX_R - gd, WX_R - 0.02, "x1"))


def wp_dring_cover():
    """PFQ10001L (2/3) – pierścień D czołowy: pokrywa (rowek) – kołnierz pompy."""
    gi, go, gd = WP_GROOVE
    return _ax(_d_section(gi + 0.1, go - 0.1, X_FL1 + 0.02, X_FL1 + gd, "x0"))


def wp_dring_port():
    """PFQ10001L (3/3) – pierścień D przelotu obudowa → blok (oś Y; rowek w czole szyjki obudowy)."""
    gi, go, gd = WP_PORT_GROOVE
    ring = _d_section(gi + 0.1, go - 0.1, -gd, -0.02, "x1")          # oś X, czoło przy x = 0
    px, pz = E.WP_PORT
    return ring.rotate(Vec(0, 0, 0), Vec(0, 0, 1), 90.0).translate(Vec(px, E.WP_PAD_FACE, pz))


def wp_nose_oring():
    """ERR6711 – pierścień O noska pompy (po zaciśnięciu: rowek r 10,2 – przejście r 12,5; szerokość 2,8 – D)."""
    x0, x1, r0 = WP_ORING
    return _ax(_d_section(r0 + 0.02, WP_NOSE_BORE_R - 0.02, x0 + 0.1, x1 - 0.1, "r_out"))


def wp_cover_screw_frames():
    """(punkt oparcia łba, kierunek trzpienia) śrub 4378449: przez pokrywę i kołnierz w gwinty uszu obudowy."""
    return [((X_CV1, *_wyz(WP_LUG_R, a)), (-1.0, 0.0, 0.0)) for a in WP_LUG_ANG]


def wp_housing_bolt_frames():
    yb = WP_PLATE[4]
    return [((bx, yb, bz), (0.0, 1.0, 0.0)) for (bx, bz) in E.WP_BOLTS]


def wp_dowel_frames():
    """Środek kołka (osadzony 8 mm, wystaje 6 mm ponad przylgę pompy wspomagania) i kierunek osi."""
    d, l, h = WP_DOWEL
    return [((WX_F - (l - h) + l / 2.0, *_wyz(WP_PAS_BOLT_R, a)), (1.0, 0.0, 0.0)) for a in WP_DOWEL_ANG]
