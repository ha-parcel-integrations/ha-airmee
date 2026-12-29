"""Which Airmee response fields are published under ``extra``, and which are not.

``extra`` holds what the parcel contract has no field for. It ends up in sensor
attributes and in events, which Home Assistant stores, so a field only reaches
it from ``EXTRA_FIELDS``. Every other known field is in ``WITHHELD_FIELDS``; one
in neither is left out and logged once, so it gets a deliberate place.
``docs/api-fields.md`` explains the choice per field and a test keeps it in
step with this module.

A path is dotted and looks through lists: ``new_timeline.courier_status`` is
``courier_status`` on every entry. Listing an object itself covers everything in it.
"""

from __future__ import annotations

import logging
from collections.abc import Iterator
from typing import Any

_LOGGER = logging.getLogger(__name__)

_NEW_ISSUE_URL = (
    "https://github.com/ha-parcel-integrations/ha-airmee/issues/new"
    "?template=unrecognised_status.yml"
)

# Response path -> name in ``extra``. A field other carriers have too gets the
# name they share; one only Airmee has keeps its own. ``normalize_parcel`` turns
# ``live_eta`` into the shared format.
EXTRA_FIELDS = {
    "courier_status_formatted": "courier_status_formatted",
    "dropoff_eta": "live_eta",
    "product_name": "product_name",
    "is_large": "is_large",
    "cold_delivery": "cold_delivery",
    "can_leave_in_front_of_door": "can_leave_in_front_of_door",
    "leave_in_front_of_door": "leave_in_front_of_door",
    "should_ring": "should_ring",
}

# Both routes return the same order record, so one list covers them.
WITHHELD_FIELDS = frozenset(
    {
        "access_via_courtyard",
        "allowed_no_of_delivery_attempts",
        "bankid_verification_pin",
        "can_return",
        "collection_point",
        "courier_full_name",
        "courier_locations",
        "courier_phone_number",
        "courier_phone_number_country_code",
        "courier_picture_url",
        "courier_type_of_vehicle",
        "customer_support_email",
        "customer_support_name",
        "customer_support_phone_number",
        "customer_support_phone_number_country_code",
        "door_access",
        "door_code",
        "door_name",
        "dropoff_earliest_time",
        "dropoff_feedback",
        "dropoff_lat",
        "dropoff_latest_time",
        "dropoff_lon",
        "dropoff_message",
        "dropoff_place_address",
        "dropoff_rating",
        "due_date",
        "floor",
        "id",
        "insertion_date",
        "intercom_number",
        "is_converted_to_pup",
        "is_flex_enabled",
        "locker_box_mark",
        "locker_description",
        "locker_location_id",
        "logo_url",
        "minimum_age",
        "needs_bankid",
        "needs_id",
        "new_timeline.courier_status",
        "new_timeline.extra_information",
        "new_timeline.time_of_event",
        "parcel_locker",
        "photos_array",
        "pickup_earliest_time",
        "pickup_eta",
        "pickup_latest_time",
        "pin",
        "proxy_personal_number",
        "qrcode",
        "receipt_id",
        "receiver_email",
        "receiver_name",
        "receiver_phone_number",
        "receiver_phone_number_country_code",
        "return_reason",
        "sender_name",
        "theme_colour",
        "theme_colour_end",
        "timeline_statuses",
        "tracking_url",
        "type_of_building",
        "type_of_order",
        "url_of_photo",
    }
)

_KNOWN_FIELDS = EXTRA_FIELDS.keys() | WITHHELD_FIELDS
# The objects whose fields are listed one by one.
_CONTAINERS = frozenset(
    path.rpartition(".")[0] for path in _KNOWN_FIELDS if "." in path
)

# Fields already reported, so each is logged once and not on every poll.
_unknown_fields_logged: set[str] = set()


def build_extra(raw: dict) -> dict[str, Any]:
    """Return the published fields of a response, flat, without the empty ones."""
    extra: dict[str, Any] = {}
    for path, name in EXTRA_FIELDS.items():
        value: Any = raw
        for key in path.split("."):
            value = value.get(key) if isinstance(value, dict) else None
        if value is not None:
            extra[name] = value
    return extra


def _unknown(value: Any, prefix: str) -> Iterator[str]:
    """Yield the path of every field we have not placed yet."""
    if isinstance(value, list):
        for item in value:
            yield from _unknown(item, prefix)
    elif isinstance(value, dict):
        for key, item in value.items():
            path = f"{prefix}{key}"
            if path in _CONTAINERS:
                yield from _unknown(item, f"{path}.")
            elif path not in _KNOWN_FIELDS:
                yield path


def warn_unknown_fields(raw: dict) -> None:
    """Log response fields we have not placed yet: names only, once each."""
    new = set(_unknown(raw, "")) - _unknown_fields_logged
    if not new:
        return
    _unknown_fields_logged.update(new)
    _LOGGER.warning(
        "Airmee sent fields this integration does not know yet. They are "
        "left out of the extra attribute; tracking is not affected. Please open "
        "an issue and paste this line (it holds field names only): %s\n  %s",
        _NEW_ISSUE_URL,
        ", ".join(sorted(new)),
    )
