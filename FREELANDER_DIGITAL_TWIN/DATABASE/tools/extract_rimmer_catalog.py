#!/usr/bin/env python3
"""
Ekstrakcja wierszy katalogu części z PDF "Freelander_Web_Cat_070517.pdf" (Rimmer Bros, 2017).

Źródło PDF (publicznie udostępnione przez Rimmer Bros na ich stronie):
    https://rimmerbros.com/images/PDFs/Freelander_Web_Cat_070517.pdf
PDF NIE jest przechowywany w repozytorium (prawa autorskie Rimmer Bros Ltd).
Pobierz go lokalnie:  python SOURCES/fetch_sources.py --only rimmer_catalog

Układ strony katalogu (ustalony empirycznie, patrz DOCUMENTATION/RESEARCH_REPORT.md):
  * 3 kolumny, każda z nagłówkiem "DESCRIPTION | QTY REQ. | PART No."
  * nagłówki sekcji: font HelveticaNeueLTCom-HvCn/BlkCn, rozmiar ~16 pt
  * podtytuły zastosowania (np. "2.0 L SERIES (TCIE) DIESEL"): HvCnO, ~10 pt
  * baner strony (silnik): FoundryMonoline-ExtraBold, ~17 pt
  * numery części: HvCn (pogrubione, nie pochyłe), 8.5 pt, wyrównane do prawej
  * separatory sekcji: linie poziome o grubości 3 pt
  * podpisy zdjęć: HvCnO 7 pt (pomijane)

Wynik: JSON z listą wierszy {page_pdf, page_printed, column, section, applicability,
banner, path (etykiety nadrzędne), description, qty, part_no, supplier_hint}.

Użycie:
    python DATABASE/tools/extract_rimmer_catalog.py PDF OUT.json [--pages 22-24]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field

import logging

logging.getLogger("pdfminer").setLevel(logging.ERROR)   # ostrzeżenia "Cannot set non-stroke color" – kosmetyczne

try:
    import pdfplumber
except ImportError:  # pragma: no cover
    sys.exit("Wymagany pakiet: pip install pdfplumber")

PART_RE = re.compile(r"^[A-Z0-9]{2,}[A-Z0-9\-]*$")
QTY_RE = re.compile(r"^(\d+(/\d+)?|A/R|AR|\d+\.\d+)$")
SUPPLIER_WORDS = {
    "land rover": "genuine_land_rover",
    "oem": "oem_supplier",
    "aftermarket": "aftermarket",
    "genuine": "genuine_land_rover",
}


@dataclass
class Column:
    x0: float          # lewa krawędź kolumny
    x1: float          # prawa krawędź kolumny
    qty_x: float       # x0 nagłówka "QTY"
    part_x: float      # x0 nagłówka "PART"
    no_x1: float       # x1 nagłówka "No." (prawa krawędź numerów części)


@dataclass
class Heading:
    col: int
    top: float
    text: str
    kind: str  # "section" | "subtitle"


@dataclass
class Sep:
    x0: float
    x1: float
    top: float


@dataclass
class Row:
    top: float
    indent: float
    desc: str = ""
    note: str = ""
    qty: str = ""
    part: str = ""
    words: list = field(default_factory=list)


def font_base(fn: str) -> str:
    return fn.split("+")[-1]


def find_columns(words) -> list[Column]:
    descs = sorted([w for w in words if w["text"] == "DESCRIPTION" and w["top"] < 70], key=lambda w: w["x0"])
    if len(descs) < 2:
        return []
    cols = []
    for i, d in enumerate(descs):
        nxt = descs[i + 1]["x0"] - 6 if i + 1 < len(descs) else d["x0"] + 178
        same = [w for w in words if abs(w["top"] - d["top"]) < 1.5 and d["x0"] < w["x0"] < nxt]
        qty = next((w for w in same if w["text"] == "QTY"), None)
        part = next((w for w in same if w["text"] == "PART"), None)
        no = next((w for w in same if w["text"].startswith("No")), None)
        if not (qty and part and no):
            continue
        cols.append(Column(x0=d["x0"] - 4, x1=nxt, qty_x=qty["x0"], part_x=part["x0"], no_x1=no["x1"]))
    return cols


def col_of(cols: list[Column], x: float) -> int | None:
    for i, c in enumerate(cols):
        if c.x0 - 2 <= x < c.x1:
            return i
    return None


def page_structure(page):
    words = page.extract_words(extra_attrs=["size", "fontname"], keep_blank_chars=False, use_text_flow=False)
    cols = find_columns(words)
    if not cols:
        return None
    headings: list[Heading] = []
    banner_words = [w for w in words if "FoundryMonoline" in w["fontname"] and w["size"] > 13 and w["top"] < 80]
    banner = " ".join(w["text"] for w in sorted(banner_words, key=lambda w: (round(w["top"] / 4), w["x0"])))
    banner = re.sub(r"\s+", " ", banner).strip()
    # Linie (nagłówki/podtytuły) grupowane po kolumnie i y
    hw = [w for w in words if w["size"] > 9.2 and w["top"] > 55 and w["top"] < 830
          and "FoundryMonoline" not in w["fontname"]]
    groups: dict = {}
    for w in hw:
        c = col_of(cols, w["x0"])
        if c is None:
            continue  # pionowy napis boczny / stopka
        fb = font_base(w["fontname"])
        kind = None
        if w["size"] >= 14 and ("HvCn" in fb or "BlkCn" in fb) and not fb.endswith("O"):
            kind = "section"
        elif 9.5 <= w["size"] <= 11 and fb.endswith("CnO"):
            kind = "subtitle"
        if kind is None:
            continue
        key = (c, round(w["top"]), kind)
        groups.setdefault(key, []).append(w)
    for (c, top, kind), ws in groups.items():
        text = " ".join(w["text"] for w in sorted(ws, key=lambda w: w["x0"]))
        headings.append(Heading(col=c, top=float(top), text=text, kind=kind))
    # Sekcje dwuliniowe (np. "Stainless Steel" / "Exhaust Silencer") – sklej
    headings.sort(key=lambda h: (h.col, h.top))
    merged: list[Heading] = []
    for h in headings:
        if merged and h.kind == "section" and merged[-1].kind == "section" and merged[-1].col == h.col \
                and 0 < h.top - merged[-1].top < 20:
            merged[-1].text += " " + h.text
            continue
        merged.append(h)
    headings = merged
    seps = [Sep(l["x0"], l["x1"], l["top"]) for l in page.lines
            if abs(l["top"] - l["bottom"]) < 1 and l.get("linewidth", 0) >= 2.5 and (l["x1"] - l["x0"]) > 100]
    return words, cols, headings, seps, banner


def sep_spans(sep: Sep, col: Column) -> bool:
    mid = (col.x0 + col.x1) / 2
    return sep.x0 - 5 <= mid <= sep.x1 + 5


def active(headings, seps, cols, c: int, y: float, kind: str, depth=0):
    """Aktywny nagłówek danego rodzaju dla wiersza w kolumnie c na wysokości y (przepływ kolumnowy)."""
    if depth > 3:
        return None
    above = [h for h in headings if h.col == c and h.kind == "section" and h.top < y]
    barrier = max([s.top for s in seps if sep_spans(s, cols[c]) and s.top < y] + [0.0])
    sec = max(above, key=lambda h: h.top) if above else None
    if sec and sec.top > barrier:
        if kind == "section":
            return sec
        subs = [h for h in headings if h.col == c and h.kind == "subtitle" and sec.top <= h.top < y]
        if subs:
            return max(subs, key=lambda h: h.top)
        return None
    # Brak nagłówka w tej kolumnie powyżej (do separatora): kontynuacja z poprzedniej kolumny
    subs_here = [h for h in headings if h.col == c and h.kind == "subtitle" and barrier < h.top < y]
    if kind == "subtitle" and subs_here:
        return max(subs_here, key=lambda h: h.top)
    if c == 0:
        return None
    below = [s.top for s in seps if sep_spans(s, cols[c]) and s.top > y]
    band_bottom = min(below) if below else 9999.0
    return active(headings, seps, cols, c - 1, band_bottom - 0.5, kind, depth + 1)


def parse_page(page, page_index: int):
    st = page_structure(page)
    if st is None:
        return []
    words, cols, headings, seps, banner = st
    out = []
    for ci, col in enumerate(cols):
        cw = [w for w in words if col.x0 - 2 <= w["x0"] < col.x1 and 52 < w["top"] < 830
              and 6.0 <= w["size"] <= 9.0]
        # Wyklucz podpisy zdjęć (HvCnO 7 pt) i tekst w obrębie nagłówków
        cw = [w for w in cw if not (font_base(w["fontname"]).endswith("HvCnO") and w["size"] < 7.6)]
        lines: dict = {}
        for w in sorted(cw, key=lambda w: (w["top"], w["x0"])):
            key = None
            for k in lines:
                if abs(k - w["top"]) < 1.6:
                    key = k
                    break
            if key is None:
                key = w["top"]
                lines[key] = []
            lines[key].append(w)
        stack: list[tuple[float, str]] = []  # (indent, label)
        last_item = None
        # Pass 1: rozbiór linii na (indent, opis, qty, part, kursywa)
        parsed = []
        for top in sorted(lines):
            ws = sorted(lines[top], key=lambda w: w["x0"])
            part_w = [w for w in ws if w["x1"] > col.part_x - 4 and "HvCn" in font_base(w["fontname"])
                      and not font_base(w["fontname"]).endswith("O") and PART_RE.match(w["text"])]
            qty_w = [w for w in ws if w["x0"] >= col.qty_x - 6 and w["x1"] <= col.part_x - 1 and QTY_RE.match(w["text"])]
            used = set(id(w) for w in part_w + qty_w)
            desc_w = [w for w in ws if id(w) not in used and w["x1"] <= max(col.qty_x - 1, col.part_x - 30)]
            if not desc_w and not part_w:
                continue
            italic = all(font_base(w["fontname"]).endswith("O") for w in desc_w) if desc_w else False
            desc = " ".join(w["text"] for w in desc_w).strip()
            indent = (desc_w[0]["x0"] - col.x0) if desc_w else 0.0
            parsed.append((top, indent, desc, qty_w, part_w, italic))
        # Pass 2: hierarchia etykiet z podglądem następnej linii (etykieta vs. zawinięty opis)
        for li, (top, indent, desc, qty_w, part_w, italic) in enumerate(parsed):
            nxt = next((p for p in parsed[li + 1:] if not p[5]), None)  # następna nie-kursywa
            if italic and not part_w:
                # notatka (kursywa) – dołącz do ostatniej pozycji
                if last_item is not None:
                    last_item["note"] = (last_item.get("note", "") + " " + desc).strip()
                continue
            if not part_w:
                deeper_next = nxt is not None and nxt[1] > indent + 1.5
                if desc.endswith(":") or deeper_next:
                    while stack and stack[-1][0] >= indent - 1.5:
                        stack.pop()
                    stack.append((indent, desc.rstrip(":").strip()))
                    last_item = None
                elif last_item is not None and abs(indent - last_item["_indent"]) < 1.5 and not qty_w:
                    last_item["description"] += " " + desc  # zawinięty opis
                else:
                    while stack and stack[-1][0] >= indent - 1.5:
                        stack.pop()
                    stack.append((indent, desc))
                    last_item = None
                continue
            while stack and stack[-1][0] >= indent - 1.5:
                stack.pop()
            sec = active(headings, seps, cols, ci, top, "section")
            sub = active(headings, seps, cols, ci, top, "subtitle")
            path = [lbl for _, lbl in stack]
            low = desc.lower()
            supplier = next((v for k, v in SUPPLIER_WORDS.items() if low.startswith(k)), "")
            item = {
                "page_pdf": page_index + 1,
                "page_printed": page_index,  # numer drukowany = strona PDF - 1 (zweryfikowane na str. 21-23)
                "column": ci + 1,
                "banner": banner,
                "section": sec.text if sec else "",
                "applicability": sub.text if sub else "",
                "path": path,
                "description": desc,
                "qty": qty_w[0]["text"] if qty_w else "",
                "part_no": part_w[-1]["text"],
                "supplier_hint": supplier,
                "note": "",
                "_indent": indent,
            }
            out.append(item)
            last_item = item
    for it in out:
        it.pop("_indent", None)
        it.pop("_closed_note", None)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pdf")
    ap.add_argument("out")
    ap.add_argument("--pages", default="", help="strona lub zakres stron PDF, np. 22 albo 22-24 (domyślnie wszystkie)")
    a = ap.parse_args(argv)
    rows = []
    with pdfplumber.open(a.pdf) as pdf:
        n = len(pdf.pages)
        if a.pages:
            bounds = [int(x) for x in a.pages.split("-")]
            s, e = bounds[0], bounds[-1]
            rng = range(s - 1, min(e, n))
        else:
            rng = range(n)
        for i in rng:
            rows.extend(parse_page(pdf.pages[i], i))
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump({"source": "Rimmer Bros Freelander catalogue 07/2017 (Freelander_Web_Cat_070517.pdf)",
                   "source_url": "https://rimmerbros.com/images/PDFs/Freelander_Web_Cat_070517.pdf",
                   "rows": rows}, f, ensure_ascii=False, indent=1)
    print(f"{len(rows)} wierszy -> {a.out}")


if __name__ == "__main__":
    main()
