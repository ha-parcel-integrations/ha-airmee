# Working in this repository

Home Assistant custom integration for **Airmee** parcel tracking.
Distributed via the Marketplace; not part of HA core. One carrier in the
[ha-parcel-integrations](https://github.com/ha-parcel-integrations) suite,
**generated from ha-carrier-template** — everything outside *Carrier-specific
notes* is suite-wide; when in doubt check the template or a sibling repo.
No DTO layer.

API mechanics — endpoints, parameters, status vocabularies — live in the
private `carrier-research/airmee/api/` and are **never** copied here.

## Shared conventions — fetch when relevant

Suite-wide rules live in
[`.github/CONVENTIONS.md`](https://github.com/ha-parcel-integrations/.github/blob/main/CONVENTIONS.md)
and are **not** repeated here. Don't fetch it every session — fetch it **before**
you act in one of these areas:

| Before you … | Fetch `CONVENTIONS.md` § |
|---|---|
| touch entities, sensors, config/options flow, coordinator, diagnostics, translations | *Home Assistant developer docs* (its table points on to the canonical HA page — don't rely on memory) |
| add/rename a parcel field, a `ParcelStatus`, or a bus event; change the sort/first-refresh; touch unmapped-status logging | *Parcel contract* — exact key set, units, sort, events + suppression; `test_parcels.py::test_normalize_publishes_exactly_the_canonical_keys` guards the key set |
| change which optional field this carrier populates vs. always returns `None` | Update `const.py`'s `CAPABILITIES` in the same commit — it feeds the comparison table on the docs site, so a field that starts (or stops) coming back non-null and isn't reflected there is a wrong claim on the website, not just a stale comment. If this carrier has more than one backend (a country-specific transport, not just a config option) with genuinely different field support, `CAPABILITIES` should be a `CAPABILITIES_BY_VARIANT` dict instead — one frozenset per backend, so a field only some backends populate doesn't get silently intersected away or overclaimed for the rest |
| ship anything that rests on unconfirmed data | *Unconfirmed data* — one-shot WARNINGs for every guessed shape/code |
| consider "fixing" a lint/pattern the skill flags (poll interval, inline client, sync requests) | *Deliberate skill divergences* — likely intentional, don't re-flag |
| commit, bump, tag, release, or write release notes; add a feature without a test | *Workflow / Commits / Versioning / Testing* |

**Suite-wide tripwires, kept inline on purpose:**
- **First refresh in `__init__.py`, before `async_forward_entry_setups`** — from
  a forwarded platform HA can't catch `ConfigEntryNotReady` and half-sets-up the
  entry. Runtime-only; tests don't catch a regression.
- **Setup stale-entity sweep is scoped to `domain == "sensor"` and skips
  `non_parcel_unique_ids`** — else it deletes the refresh button / the
  summary+diagnostic sensors. Add a new non-parcel sensor's unique_id to the set.
- **Per-parcel sensors are removed by the summary sensor** via
  `entity_registry.async_remove` (self-removal races and leaves ghosts).
- **The pickup-point summaries are a pair.** A carrier that can deliver to a
  pickup point or locker exposes both `en_route_to_pickup_point` and
  `awaiting_pickup`, even before a real parcel has shown the status or flag
  (they read 0 until then; record it in `PENDING_*`). A carrier without pickup
  points exposes neither and keeps `pickup` constantly False.
  See *Parcel contract* in `CONVENTIONS.md`. Say "pickup point", not
  "ServicePoint"/"parcel shop"/"locker", for the generic concept; the
  example carrier demonstrates both canonical sensors.
  Airmee exposes both (see *Window, pickup and sensors* below).

## Carrier-specific notes

**API mechanics live in `carrier-research/airmee/api/` (private research
repo)** — endpoints, parameters, the response object and the status
vocabulary. This section is integration-level decisions only.

**Pre-release (pre-1.0).** The order object and the closed `CourierStatus` enum
were read off the Airmee app's data model, not off a captured parcel. One
consented account-route parcel has since settled the dropoff window and two
formatted status texts, and one parcel seen on both routes (#1) confirmed the
tracking route's enum and window; the rest of the checklist below is still
assumption, so the WARNING net stays up (unmapped status, schema
drift, unreadable time, and — while `STATUS_MAP_VALIDATED` is `False` — each
mapped value the first time it is seen, since the map as a whole is still the
app's, not a parcel's). Do not move to 1.0.0 before the checklist is clear.

**Two sources in one domain — `tracking/` and `account/` packages.** Each owns
its client and coordinator; `coordinator.py` at package root is the shared
base (dynamic polling, events, active/delivered split) and `parcels.py` the
shared normaliser and status map, because both routes return the same order
object. `entry.data[CONF_SOURCE]` (`tracking` / `account`) picks the source;
**every read defaults to tracking** (that default is the migration — keep it on
any new dispatch site, `is_account_entry()` in `__init__.py`).
`single_config_entry` is deliberately absent: one account entry per phone
number plus one tracking entry.

**Tracking source (code-based).** Each tracking-link token plus the recipient's
`phone_number_hash`. The hash is secret `entry.data`, never an option; tokens
are options. Tokens are opaque and case-sensitive: trim whitespace only, no
format regex. 401/403 raises `ConfigEntryAuthFailed` (reconfigure re-asks the
hash); an empty `order_details` is *not* an auth failure — an expired tracker
looks the same — it yields the "unknown" placeholder and one WARNING. The
`track_parcel`/`untrack_parcel` services only ever see tracking entries; an
account entry never absorbs a parcel, and the services go when the last
*tracking* entry unloads.

**Account source (inbox).** Phone-OTP login is a two-step config flow
(`account` → `otp`); `temp_token` and `otp_hash_code` live only on the running
flow object. Only `access_token` + `refresh_token` are persisted — never the
phone number (the unique id is a hash of country code + number, so reauth can
refuse a different account). The `Authorization` header is the raw token, no
`Bearer`. On a 401 the client rotates **both** tokens through the refresh
route, persists the pair through a callback into `entry.data`, and replays the
request once; concurrent 401s share one refresh (lock + compare of the stale
token).

**Only an outright rejection kills the tokens.** A refresh answering 400/401/403,
or a 200 whose body has no usable token pair, raises `ConfigEntryAuthFailed`;
a 429 or 5xx raises a plain `AirmeeAccountError` so the poll retries with the
stored pair intact. Mapping a transient outage to an auth failure would drag
the user back through the whole SMS login for nothing — don't "simplify" the
status split back into `!= 200`. A second 401 after a successful refresh is an
auth failure, and reauth re-runs the OTP flow.

The account **unique id is a hash of a normalised** country code + number
(digits only, `+`/`00` prefix and the national trunk zero stripped) — the API
still receives exactly what the user typed. Hashing the raw form made `+46` and
`0046`, or a number with and without its leading zero, two different accounts,
so reauth aborted with `wrong_account` and locked the user out of their own
entry.

Account polling never suspends and never skips delivered orders. No token, OTP
code or phone number may reach a log line or exception message — unconfirmed
shapes are reported by `_warn_shape`, which logs the call and the top-level
**key names** only, never a value.

**Status: enum first, text as fallback.** The status is
`new_timeline[-1].courier_status`; `courier_status_formatted` is mapped only
when the raw enum is absent, and only for unambiguous strings. A real
account-route parcel carried only the text, so there the text map is the status
source: add each string as it is seen. The tracking route does carry the
enum per `new_timeline` event (#1). `picked up` reading as `in_transit` while
`your product has been picked up` reads as `out_for_delivery` is not a
contradiction — the app shows "On its way" for the second one, and its courier
event says the delivery route has started (#3). An unmapped
value falls back to the newest earlier timeline event that does map, and only
then to `unknown` — never `delivered`; the one-shot WARNING fires either way.
`EDIT` is in `_NON_STATUS_CODES`, not the status map: it records that the order
was amended, so it never becomes the status and never warns. Delivered is
exactly the two `*DROPOFF_CONFIRMED` values. `returning` is unused.

**Window, pickup and sensors.** `planned_from`/`planned_to` come from
`planned_window` (zone: Home Assistant's, because Airmee spans several
countries): a window keeps both ends, a lone moment (`dropoff_eta`, equal ends)
ends at 23:59:59 that day. `planned_for_status` empties them at
`at_pickup_point`, `returning` and `delivered`. `delivered_at` is the newest
`DELIVERED`-mapped event's time (so a later `EDIT` does not move it), else
`dropoff_eta`. `pickup` is `is_pickup(None, ...)`: Airmee has no route field, so
it turns true when a timeline event reaches `at_pickup_point` and stays true
after collection; `pickup_point` stays `None` (no source). `pickup` is only
known on arrival, so `en_route_to_pickup_point` (pickup parcels not yet at the
point and not returning) reads 0 until Airmee reveals a pickup point earlier;
that is a pending item, not a reason to drop the sensor. `awaiting_pickup`
lists parcels at the point.

**`None` on purpose** (`CAPABILITIES_BY_VARIANT`: Tracking = `url`,
`delivery_window`, `history`; Account = `delivery_window`, `history`): the
dropoff fields (`dropoff_earliest_time`, `dropoff_latest_time`, `dropoff_eta`)
are Unix seconds sent as decimal strings, confirmed on both routes (the same
parcel gave the same window on each, #1), so `planned_from`/`planned_to` are
filled and `delivery_window` is claimed for both. Any other shape stays `None`
with the one-shot WARNING (`PLANNED_TIMES_VALIDATED` is the switch). `pickup_point`, `receiver`, `weight`, `dimensions` have no
confirmed source. Times are accepted only as Unix seconds in a plausible range,
as a number or a string of digits. On a delivered order the account route has
no timeline, but `dropoff_eta` holds the drop-off moment (matched the Airmee
app to the minute on four deliveries), so `delivered_at` falls back to it.

**Barcode.** Tracking: the user's token (the record's own `id` is unconfirmed).
Account: the order's `id`, else `receipt_id`; an order with neither is skipped.

**`extra` is an allowlist.** `extra_fields.py` places every known order field in
`EXTRA_FIELDS` or `WITHHELD_FIELDS`, one list for both sources because they
share the order record. A field is published only when it is non-personal, about
the parcel or its delivery, and useful in an automation; one in neither set is
logged once, by name only. Placing a field means changing the set and its row in
`docs/api-fields.md`; a test compares the two. `live_eta` is `dropoff_eta` as an
ISO string, left out once delivered because it then holds the delivery moment.
Six published fields have no confirmed type (`_TYPE_STILL_OPEN` in the test):
their names were seen on a real order, their values were not. The whole record
stays on `coordinator.orders` for diagnostics, where `diagnostics.py` redacts
exact keys plus any key containing a sensitive `_`-separated word (name, address,
phone, lat/lng, token, hash, url, pin, qr…) — keys are kept, values replaced.

**Still to confirm with a real parcel:** whether `id`/`receipt_id` is stable and
non-personal; the shape of `collection_point`/`parcel_locker`; the
accepted `country_code` format (entered verbatim); the exact shape of the
refresh and `deliveries` responses.

**Confirmed (#7):** the consumer link is the hash route
`https://tracking.airmee.com/#/track/<token>`; the path form without `#` is a
404. The page sends the visitor to `#/verify-phone/<token>` first, then calls
`track_by_url`, which is still the route the site itself uses.

**Confirmed (#2):** the hash is enforced. A missing or wrong hash gets the same
empty `200` as an unknown token, so setup keeps asking for it and the empty
answer cannot be turned into an auth failure.

## Options and reloads

For code-based carriers, the options flow starts with exactly `Parcels` and
`Settings` — or, where the carrier supports outgoing parcels, `Incoming
parcels` / `Outgoing parcels` / `Settings` (see the next section).
`Parcels` is one editable multi-code list; `Settings` is
a flat form — some carriers use one sectioned form
(`data_entry_flow.section`) instead; both are generator variants, not carrier
decisions. Changes apply without a restart. Two models, **do not mix them**:
- **Account-less carriers** (the default, and the `--auth byo-key` build) apply
  changes live: an update listener calls `async_request_refresh()`, so
  added/removed parcel sensors appear immediately (this is also the resume
  path after polling has fully suspended — see "Dynamic polling" below).
- **Account-based carriers** call `async_schedule_reload` on submit and register
  **no** update listener. Combining a listener with a reload-on-update flow is
  deprecated, an error in HA 2026.12+.

## Auth models

Three `--auth` builds, one axis: **what the config flow asks for and
validates**, not how tracking works. `none` and `byo-key` both key tracking on
codes the user types in (`Parcels`/`Settings` options, `track_parcel` /
`untrack_parcel` services, the account-less coordinator and its full-stop /
delivered-skip behaviour below) — `byo-key` only adds a required key field
validated against the carrier's **official** API at setup, the key in
`entry.data`, and a reauth flow for when the key is rotated or revoked outside
Home Assistant (the client's auth error from any per-parcel fetch raises
`ConfigEntryAuthFailed` for the whole poll — one credential covers every
tracked code, so a rejected key is never treated as one parcel's problem).
`credentials` is the only one that changes the *tracking* model too (an
account feed, not user-entered codes) — see the split above.

Reach for `byo-key` only when carrier-research has already established that
the carrier's *unauthenticated/consumer* surface is unusable (bot-walled,
requires a session a script can't hold) and that the *official* developer key
is reachable by a private individual — `key_access: consumer` in the research
doc's front matter, not `business`. A `business`-gated key is a wall, not a
BYO key, whatever the portal's own copy claims (see
`carrier-research/AGENTS.md`'s "Standing rulings").

## Incoming and outgoing parcels

**Add outgoing support whenever the carrier lets a consumer send a parcel** —
a C2C shipment, a locker drop-off, a marketplace or returns label. It is not
an optional extra to bolt on later: without it a parcel the user sent counts
towards `incoming_active` and sits on their dashboard next to the ones they
are waiting for. A carrier that genuinely has no consumer-sending surface is
exempt — say so in *Carrier-specific notes* so the gap reads as a decision.

Where the direction comes from has exactly two answers, and which one applies
follows from the carrier, not from taste:

- **Account-based** — the account feed distinguishes them, so derive it and
  never ask the user. A shipment matching neither side logs a one-shot
  warning and defaults to incoming rather than disappearing from every list.
  That is either one call split on a direction field, or a separate "sent"
  endpoint.
- **Account-less** — the payload cannot reveal it (the user's own parcel and
  a stranger's look alike, and there is no account identity to compare a
  party against), so the **user declares it per parcel**: two menu entries in
  the options flow, each the same multi-code list, plus a `direction` field on
  `track_parcel`. Store it as `CONF_DIRECTION` on the `CONF_PARCELS` dicts,
  defaulting to incoming, so entries written before the option existed need no
  migration. Re-filing a code under the other direction moves it instead of
  erroring — that is the correction path.
  **Never infer direction from free-text event wording**: a handover sentence
  that happens to name the drop-off point is not a structured field, says
  nothing before handover, and silently ties the split to one locale.

Above that split the shape is identical either way, and is suite-wide:
`coordinator.outgoing` / `coordinator.delivered_outgoing` alongside `data` /
`delivered`; `outgoing_parcels` + `outgoing_delivered_parcels` summary
sensors (their unique_ids belong in `non_parcel_unique_ids`); per-parcel
sensors spawned for **both** directions; the
`<domain>_outgoing_parcel_status_changed` / `_outgoing_parcel_delivered`
event pair, with **no** `registered` and no delivery-time event for outgoing;
`awaiting_pickup`, `next_delivery` and the calendar staying incoming-only;
and both new lists in `diagnostics.py`. The aggregator needs no change — it
buckets on the sensor suffix and the event prefix. Also set
`directions: incoming+outgoing` for the carrier in the docs site's
`data/carriers.yml`.

## Tracking-code validation

In code-based carriers (account-based sources have no code entry),
`valid_tracking_code` in `config_flow.py` accepts every non-empty code — no
format regex. This is a suite-wide convention, not a per-carrier TODO: real
tracking-number formats vary too much across carriers, and are often not
fully confirmed even for this one, to gate on a guessed shape. A too-strict
regex risks rejecting a genuinely valid code; an actually-bad code just comes
back "not found" on the next poll, which is a far cheaper failure mode. Do
not add one back in, even once the format is confirmed.

## Dynamic polling

There is no user-facing polling interval — this is a deliberate suite-wide
choice, not a gap. `coordinator.py`'s `_hottest_tier_minutes` /
`_next_update_interval` recompute `update_interval` at the end of every
refresh. The reference carrier in `ha-carrier-template` (its `coordinator.py`)
is the canonical implementation every carrier mirrors; the design rationale (quiet window, tiers, stagger,
backoff, delivered-skip) is spelled out below.

- **Quiet window:** no polling 00:00–06:00 local time, except two daily
  anchors (~00:00 and ~06:00) for overnight / end-of-day catch-up.
- **Tiers while polling:** *hot* (15 min) when a tracked, not-yet-delivered
  parcel is `out_for_delivery` within an hour of its `planned_from` (or has no
  `planned_from` at all); *mid* (45 min) for anything else still in flight —
  `problem`/`returning` included, deliberately not hot. Account-based carriers
  never fully stop even with nothing hot or in transit: the mid-tier poll is
  also how a new shipment gets discovered.
- **Full stop (account-less carriers only):** `update_interval = None` when
  nothing is tracked or every tracked parcel is delivered. Resumes the moment
  a parcel is added back, via the options-flow refresh above.
- **Stagger:** a small, stable per-install offset (hash of the config entry
  id) is added to every computed interval so installs don't all hit an anchor
  or tier boundary at the same second.
- **429 backoff:** a 429 anywhere in a poll raises `UpdateFailed` with
  `retry_after` — the carrier's own `Retry-After` header if present, otherwise
  an exponential backoff tracked per-coordinator. `api.py`'s
  `…ApiError.status_code` / `.retry_after` carry this from the HTTP layer.
- **Delivered codes are skipped from the fetch (account-less carriers only):**
  once a tracking code's payload comes back `delivered`, `coordinator.py`
  excludes it from the next cycle's fetch — its payload can never change
  again. `self._delivered_codes` (keyed on the tracking code, not the barcode)
  is rebuilt from each cycle's results and intersected with the tracked set on
  untrack. The code stays in the options list, keeps its sensor and its
  cached payload, and still shows under the retention window — it just costs
  no more requests. `coordinator.delivered_codes` surfaces the count in
  diagnostics. Account-based carriers have nothing to skip here — one account
  call already returns everything, so they either have no `delivered_codes` or
  it is always empty.

A carrier that genuinely throttles or soft-bans traffic harder than the 429
backoff handles is a documented, local divergence from this in that one
repo's own `AGENTS.md` — not a generator flag.

## Module layout

| File | Carrier-specific? |
|---|---|
| `tracking/api.py`, `account/client.py` (HTTP clients, error types) | **yes** |
| `const.py` (domain, URLs, `ParcelStatus`, option keys) | partly (URLs) |
| `parcels.py` (status map, `normalize_parcel`, history, sort, filters — pure, no I/O) | partly (the status map, `normalize_parcel`) |
| `coordinator.py` (shared base), `tracking/coordinator.py`, `account/coordinator.py` | mostly not |
| `config_flow.py` | partly (code validation; key/credential validation on `--auth byo-key`/`credentials`) |
| `sensor.py` / `button.py` / `calendar.py` / `device_trigger.py` | no |
| `device.py` (shared device-info helper) | no |
| `diagnostics.py` | partly (`TO_REDACT`) |
| `services.py` (`track_parcel` / `untrack_parcel`, account-less only) | no |

`parcels.py` is deliberately free of I/O and HA objects so the per-carrier part
stays unit-testable without Home Assistant. Config: `ConfigEntry.runtime_data`
(typed, no `hass.data`), `PARALLEL_UPDATES = 0`, coordinator takes
`config_entry=entry`. `aiohttp.ClientError` is caught **per parcel** in the gather
loop (one bad parcel doesn't fail the poll) but **not** around the whole update
(the coordinator wraps that). Entities: `has_entity_name` + `translation_key`,
`icons.json`, translated units, `_attr_attribution`, `_unrecorded_attributes` on
anything with a parcel list or `extra`. Over-redact diagnostics — they get pasted
into public issues.

## Running tests

```
python -m pytest tests/ --cov=custom_components.airmee
```

Coverage must stay **above 95%** (silver `test-coverage` rule). Run before
committing. A code change updates the README + this file + `docs/` in the same
commit; the API reference lives in your own private research notes, never in
this repo.
