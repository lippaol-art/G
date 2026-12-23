#!/usr/bin/env python3
"""Kinematyka układu korbowo-tłokowego i rozrządu L-Series (model referencyjny dla przeglądarki i testów).

Dane: MODELS_3D/engine_l_series/manifest.json → "kinematics" (skok B; długość korbowodu, fazy i krzywki – D).
Wzory (θ – kąt obrotu wału [°], 0 = GMP sprężania cylindra 1; R – promień wykorbienia; L – długość korbowodu):
    położenie sworznia nad osią wału:  z(θ) = R·cos θc + √(L² − R²·sin² θc),   θc = θ + faza czopa cylindra
    prędkość tłoka:                    v = dz/dt = dz/dθ · ω  (różniczkowanie analityczne)
    wznios zaworu (popychacz płaski):  h = max(0, (r_b + h_max − r_n)·cos((θ − θ_szczyt)/2) − (r_b − r_n))
Użycie:  python ENGINE/sim/kinematics.py [--rpm 4000] [--plot]
Wynik:   ENGINE/sim/out/kinematics_720.csv (+ DOCUMENTATION/img/kinematics_720.png przy --plot)
Ograniczenia: kinematyka sztywna, bez luzów, odkształceń i dynamiki rozrządu; status wyników = status danych (D).
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load_kinematics() -> dict:
    return json.loads((ROOT / "MODELS_3D/engine_l_series/manifest.json").read_text(encoding="utf-8"))["kinematics"]


def tdc_deg(k: dict, cyl: int) -> float:
    return 180.0 * k["firing_order"].index(cyl)


def piston_z(k: dict, cyl: int, theta: float) -> float:
    R, L = k["crank_radius_mm"], k["conrod_length_mm"]
    t = math.radians(theta + k["crank_pin_phase_deg"][cyl - 1])
    return R * math.cos(t) + math.sqrt(L * L - (R * math.sin(t)) ** 2)


def piston_dz_dtheta(k: dict, cyl: int, theta: float) -> float:
    """dz/dθ [mm/rad]."""
    R, L = k["crank_radius_mm"], k["conrod_length_mm"]
    t = math.radians(theta + k["crank_pin_phase_deg"][cyl - 1])
    s = R * math.sin(t)
    return -R * math.sin(t) - (R * R * math.sin(t) * math.cos(t)) / math.sqrt(L * L - s * s)


def valve_lift(k: dict, cyl: int, kind: str, theta: float) -> float:
    peak = k["inlet_peak_deg"] if kind == "inlet" else k["exhaust_peak_deg"]
    d = (theta - (tdc_deg(k, cyl) + peak)) % 720.0
    if d > 360.0:
        d -= 720.0
    rb, rn, h = k["cam_base_r_mm"], k["cam_nose_r_mm"], k["valve_lift_mm"]
    return max(0.0, (rb + h - rn) * math.cos(math.radians(d / 2.0)) - (rb - rn))


def stroke_name(k: dict, cyl: int, theta: float) -> str:
    a = (theta - tdc_deg(k, cyl)) % 720.0
    return "praca" if a < 180 else "wydech" if a < 360 else "dolot" if a < 540 else "sprężanie"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rpm", type=float, default=4000.0)
    ap.add_argument("--plot", action="store_true")
    a = ap.parse_args(argv)
    k = load_kinematics()
    omega = a.rpm * 2 * math.pi / 60.0
    out = ROOT / "ENGINE/sim/out"
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for th10 in range(0, 7200, 5):
        th = th10 / 10.0
        r = {"crank_deg": th}
        for c in (1, 2, 3, 4):
            r[f"z{c}_mm"] = round(piston_z(k, c, th), 4)
            r[f"v{c}_m_s"] = round(piston_dz_dtheta(k, c, th) * omega / 1000.0, 4)
            r[f"in{c}_mm"] = round(valve_lift(k, c, "inlet", th), 4)
            r[f"ex{c}_mm"] = round(valve_lift(k, c, "exhaust", th), 4)
        rows.append(r)
    with open(out / "kinematics_720.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    vmax = max(abs(r["v1_m_s"]) for r in rows)
    mean_v = 2 * k["stroke_mm"] / 1000.0 * a.rpm / 60.0
    print(f"skok {k['stroke_mm']} mm; średnia prędkość tłoka przy {a.rpm:.0f} obr/min = 2·s·n = "
          f"2·{k['stroke_mm'] / 1000:.4f}·{a.rpm / 60:.3f} = {mean_v:.2f} m/s; maks. |v| = {vmax:.2f} m/s (L = "
          f"{k['conrod_length_mm']} mm – założenie D); czas otwarcia zaworu {k['event_duration_geom_deg']}° OWK")
    print(f"zapisano {out.relative_to(ROOT)}/kinematics_720.csv ({len(rows)} wierszy)")
    if a.plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        th = [r["crank_deg"] for r in rows]
        fig, ax = plt.subplots(2, 1, figsize=(11, 7), sharex=True)
        for c, ls in ((1, "-"), (2, "-"), (3, "--"), (4, "--")):      # 1 i 4 oraz 2 i 3 mają te same położenia
            ax[0].plot(th, [r[f"z{c}_mm"] for r in rows], ls, label=f"cyl {c}")
        ax[0].set_ylabel("położenie sworznia nad osią wału [mm]")
        ax[0].legend(ncol=4, fontsize=8)
        ax[0].set_title("L-Series 20T2N – kinematyka (skok 88,9 mm: B; korbowód 145 mm i krzywki: założenia D)")
        ax[1].plot(th, [r["in1_mm"] for r in rows], label="dolot cyl 1")
        ax[1].plot(th, [r["ex1_mm"] for r in rows], label="wydech cyl 1")
        ax[1].set_ylabel("wznios zaworu [mm]")
        ax[1].set_xlabel("kąt obrotu wału [°] (0 = GMP sprężania cyl. 1; kolejność pracy 1-3-4-2)")
        ax[1].legend(fontsize=8)
        for x in ax:
            x.grid(alpha=0.3)
            x.set_xticks(range(0, 721, 90))
        img = ROOT / "DOCUMENTATION/img/kinematics_720.png"
        img.parent.mkdir(parents=True, exist_ok=True)
        fig.tight_layout()
        fig.savefig(img, dpi=110)
        print(f"zapisano {img.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
