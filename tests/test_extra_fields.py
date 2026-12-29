"""Tests for the published and withheld fields of ``extra``."""

import logging
import re
from pathlib import Path

from custom_components.airmee.extra_fields import (
    _CONTAINERS,
    EXTRA_FIELDS,
    WITHHELD_FIELDS,
    build_extra,
    warn_unknown_fields,
)
from custom_components.airmee.parcels import normalize_parcel

from .payloads import active_sample, delivered_sample

_DOC = Path(__file__).parent.parent / "docs" / "api-fields.md"

# Published before the list existed; seen by name on a real order, not by value.
_TYPE_STILL_OPEN = {
    "can_leave_in_front_of_door",
    "cold_delivery",
    "is_large",
    "leave_in_front_of_door",
    "product_name",
    "should_ring",
}


def test_live_eta_is_an_iso_moment_until_delivery():
    raw = active_sample()
    raw["dropoff_eta"] = "1777463000"
    assert normalize_parcel(raw)["extra"]["live_eta"] == "2026-04-29T11:43:20+00:00"
    raw["dropoff_eta"] = "soon"
    assert "live_eta" not in normalize_parcel(raw)["extra"]
    assert "live_eta" not in normalize_parcel(delivered_sample())["extra"]


def test_extra_leaves_out_empty_fields_but_keeps_false():
    raw = {"is_large": False, "should_ring": None}
    assert build_extra(raw) == {"is_large": False}


def test_extra_of_an_unknown_parcel_is_empty():
    assert normalize_parcel({}, tracking_code="tok")["extra"] == {}


def test_known_payloads_log_nothing(caplog):
    for sample in (active_sample(), delivered_sample(), {}):
        warn_unknown_fields(sample)
    assert not caplog.records


def test_unknown_fields_are_logged_once_by_name_only(caplog):
    raw = active_sample()
    raw["brand_new"] = "secret-1"
    for item in raw["new_timeline"]:
        item["depot"] = "secret-2"

    warn_unknown_fields(raw)
    warn_unknown_fields(raw)

    assert len(caplog.records) == 1
    assert caplog.records[0].levelno == logging.WARNING
    assert "brand_new, new_timeline.depot" in caplog.text
    assert "secret" not in caplog.text


def test_the_document_matches_the_module():
    text = _DOC.read_text("utf-8")
    rows = re.findall(
        r"^\| `([^`]+)` \| ([^|]+) \| [^|]+ \| (?:`([^`]+)`|–) \|", text, re.MULTILINE
    )
    assert len(rows) == len({field for field, _, _ in rows})
    assert {field: name for field, _, name in rows if name} == EXTRA_FIELDS
    assert {field for field, _, name in rows if not name} == WITHHELD_FIELDS
    # What we publish has a type someone can build on, these aside.
    untyped = {field for field, kind, name in rows if name and kind == "not confirmed"}
    assert untyped == _TYPE_STILL_OPEN
    # Every object listed field by field has its own section, holding its fields.
    top, *sections = re.split(r"^## `([^`]+)`$", text, flags=re.MULTILINE)
    assert set(sections[::2]) == _CONTAINERS
    assert not re.search(r"^\| `[^`]+\.", top, re.MULTILINE)
    for name, body in zip(sections[::2], sections[1::2], strict=True):
        fields = re.findall(r"^\| `([^`]+)`", body, re.MULTILINE)
        assert fields
        assert all(field.startswith(f"{name}.") for field in fields)
