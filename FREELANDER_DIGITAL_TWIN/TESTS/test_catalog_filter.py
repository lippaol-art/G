"""Reguły dopasowania wierszy katalogu do egzemplarza (MY1999, 2.0 L-Series, 5d, LHD, manual, A/C, ABS, szyberdach,
tapicerka materiałowa). Wiersze są syntetyczne – test nie wymaga PDF katalogu."""
import pytest

from build_catalog_subset import fit_for

BASE = {"page_printed": 21, "banner": "2.0 L SERIES (TCIE) DIESEL", "section": "Cylinder Block",
        "applicability": "2.0 L SERIES (TCIE) DIESEL", "path": [], "description": "CYLINDER BLOCK, new", "qty": "1", "note": ""}


def row(**kw):
    r = dict(BASE)
    r.update(kw)
    return r


@pytest.mark.parametrize("kw, fit, reason", [
    ({}, "yes", None),
    ({"page_printed": 5}, "excluded", "accessory_or_intro_page"),
    ({"banner": "1.8 K SERIES PETROL", "applicability": "1.8 K SERIES"}, "excluded", "other_engine_page"),
    ({"note": "RHD"}, "excluded", "rhd_only"),
    ({"note": "LHD & RHD"}, "yes", None),
    ({"description": "GEAR LEVER, automatic"}, "excluded", "automatic"),
    ({"section": "Seats", "description": "SEAT COVER, leather"}, "excluded", "non_cloth_trim"),
    ({"note": "3 door"}, "excluded", "3_door_or_commercial"),
    ({"note": "without air con"}, "excluded", "without_ac"),
    ({"note": "UP TO VIN WA999999"}, "excluded", "vin_upto_earlier_my"),
    ({"note": "UP TO VIN XA504880"}, "needs_vin", "vin_change_point:"),
    ({"note": "VIN XA504881 ON"}, "needs_vin", "vin_change_point:"),
    ({"note": "VIN YA000001 ON"}, "excluded", "vin_from_later_my"),
    ({"note": "114 teeth"}, "needs_engine_no", "engine_number_change_point"),
])
def test_fit_rules(kw, fit, reason):
    got_fit, reasons = fit_for(row(**kw))
    assert got_fit == fit, (got_fit, reasons)
    if reason:
        assert any(r.startswith(reason) for r in reasons), reasons
