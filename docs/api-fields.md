# API fields

Every field we know of in the carrier's tracking response, what the integration
uses it for, and whether it is in a parcel's `extra` attribute.

`extra` holds useful details that have no attribute of their own, as the carrier
sends them unless the table says otherwise. A field the carrier leaves empty is
not there. The other fields are left out because the parcel's own attributes
already carry them, because they are personal, or because nobody has needed them
yet.

A field the carrier adds later is left out too, and its name is logged once per
restart so it can be given a place here. Missing a field? Open an issue and say
what you want to use it for.

A type is *not confirmed* until we have seen the field in a real response.

Tracking links and the account use the same order record, so there is one list.
*Sent by* says on which of the two we have seen a field. An account sends more
fields once a parcel is delivered. *Not seen yet* is a field we only know from
the carrier's app.

## Top level

| Field | Type | Sent by | In `extra` as | Used by the integration for | Why |
|---|---|---|---|---|---|
| `courier_status_formatted` | string | both | `courier_status_formatted` | `status`, `raw_status` | The readable status; `raw_status` holds a code on the tracking route |
| `dropoff_eta` | string of digits: Unix seconds | both | `live_eta` | `planned_from`, `delivered_at` | The expected moment, published as an ISO 8601 string until the parcel is delivered |
| `product_name` | not confirmed | account | `product_name` | – | A name the carrier gives; what it holds is not confirmed |
| `is_large` | not confirmed | account | `is_large` | – | Useful to know before the parcel arrives |
| `cold_delivery` | not confirmed | account | `cold_delivery` | – | Tells whether the parcel is delivered chilled |
| `can_leave_in_front_of_door` | not confirmed | account | `can_leave_in_front_of_door` | – | Tells whether the parcel may be left at the door |
| `leave_in_front_of_door` | not confirmed | account | `leave_in_front_of_door` | – | Tells whether the parcel will be left at the door |
| `should_ring` | not confirmed | account | `should_ring` | – | Tells whether the courier rings the bell |
| `dropoff_earliest_time` | string of digits: Unix seconds | both | – | `planned_from` | Already in `planned_from` |
| `dropoff_latest_time` | string of digits: Unix seconds | both | – | `planned_to` | Already in `planned_to` |
| `id` | string | account | – | `barcode` | Already in `barcode` |
| `receipt_id` | string | tracking | – | `barcode` when there is no `id` | The Shipment ID in the app; being looked at in #17 |
| `sender_name` | string | account | – | `sender` | Already in `sender` |
| `tracking_url` | not confirmed | account | – | – | Opens the parcel |
| `type_of_order` | string, such as `store_order` | both | – | – | Not needed so far |
| `collection_point` | not confirmed | both | – | – | Its contents have not been seen |
| `parcel_locker` | not confirmed | both | – | – | Its contents have not been seen |
| `is_converted_to_pup` | not confirmed | both | – | – | Not needed so far |
| `pickup_earliest_time` | not confirmed | account | – | – | Not needed so far |
| `pickup_latest_time` | not confirmed | account | – | – | Not needed so far |
| `pickup_eta` | not confirmed | account | – | – | Not needed so far |
| `due_date` | not confirmed | account | – | – | Not needed so far |
| `insertion_date` | not confirmed | account | – | – | Not needed so far |
| `is_flex_enabled` | not confirmed | account | – | – | Not needed so far |
| `allowed_no_of_delivery_attempts` | not confirmed | account | – | – | Not needed so far |
| `can_return` | not confirmed | account | – | – | Not needed so far |
| `needs_id` | not confirmed | account | – | – | Not needed so far |
| `minimum_age` | not confirmed | account | – | – | Not needed so far |
| `courier_type_of_vehicle` | not confirmed | account | – | – | Not needed so far |
| `dropoff_rating` | not confirmed | account | – | – | Not needed so far |
| `logo_url` | not confirmed | account | – | – | Not needed so far |
| `theme_colour` | not confirmed | account | – | – | Not needed so far |
| `theme_colour_end` | not confirmed | account | – | – | Not needed so far |
| `customer_support_name` | not confirmed | account | – | – | Not needed so far |
| `customer_support_email` | not confirmed | account | – | – | Not needed so far |
| `customer_support_phone_number` | not confirmed | account | – | – | Not needed so far |
| `customer_support_phone_number_country_code` | not confirmed | account | – | – | Not needed so far |
| `timeline_statuses` | not confirmed | tracking | – | – | Not needed so far |
| `needs_bankid` | not confirmed | not seen yet | – | – | Not needed so far |
| `receiver_name` | not confirmed | account | – | – | Personal |
| `receiver_email` | not confirmed | account | – | – | Personal |
| `receiver_phone_number` | not confirmed | account | – | – | Personal |
| `receiver_phone_number_country_code` | not confirmed | account | – | – | Personal |
| `courier_full_name` | not confirmed | account | – | – | Personal |
| `courier_phone_number` | not confirmed | account | – | – | Personal |
| `courier_phone_number_country_code` | not confirmed | account | – | – | Personal |
| `courier_picture_url` | not confirmed | account | – | – | Personal |
| `dropoff_place_address` | not confirmed | account | – | – | Personal |
| `dropoff_lat` | not confirmed | account | – | – | Personal |
| `dropoff_lon` | not confirmed | account | – | – | Personal |
| `dropoff_feedback` | not confirmed | account | – | – | Personal |
| `dropoff_message` | not confirmed | account | – | – | Personal |
| `floor` | not confirmed | account | – | – | Personal |
| `type_of_building` | not confirmed | account | – | – | Personal |
| `pin` | not confirmed | account | – | – | Opens something or gives access |
| `door_code` | not confirmed | account | – | – | Opens something or gives access |
| `door_name` | not confirmed | account | – | – | Opens something or gives access |
| `door_access` | not confirmed | account | – | – | Opens something or gives access |
| `intercom_number` | not confirmed | account | – | – | Opens something or gives access |
| `access_via_courtyard` | not confirmed | account | – | – | Opens something or gives access |
| `qrcode` | not confirmed | not seen yet | – | – | Opens something or gives access |
| `bankid_verification_pin` | not confirmed | not seen yet | – | – | Opens something or gives access |
| `locker_box_mark` | not confirmed | not seen yet | – | – | Opens something or gives access |
| `proxy_personal_number` | not confirmed | not seen yet | – | – | Personal |
| `courier_locations` | not confirmed | not seen yet | – | – | Personal |
| `photos_array` | not confirmed | not seen yet | – | – | Personal |
| `url_of_photo` | not confirmed | not seen yet | – | – | Personal |
| `return_reason` | not confirmed | not seen yet | – | – | Personal |
| `locker_location_id` | not confirmed | not seen yet | – | – | Personal |
| `locker_description` | not confirmed | not seen yet | – | – | Personal |

## `new_timeline`

A list of objects: every status so far. `new_timeline.courier_status` means
`courier_status` on every entry. Turn on the parcel history option to get these
as the `history` attribute.

| Field | Type | Sent by | In `extra` as | Used by the integration for | Why |
|---|---|---|---|---|---|
| `new_timeline.courier_status` | string, such as `SCAN` | tracking | – | `status`, `raw_status`, `history` | Already in `history` |
| `new_timeline.time_of_event` | not confirmed | tracking | – | `history`, `delivered_at` | Already in `history` |
| `new_timeline.extra_information` | object: `owner`, `reason`, `courier_full_name` | tracking | – | – | Personal |
