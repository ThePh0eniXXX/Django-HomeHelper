# Domain model

Two layers:

1. **Multi-tenant layer** (`User`, `Household`, `HouseholdMembership`, `HouseholdInvitation`) —
   specific to HomeHelper, not present in Grocy (which is single-user/single-household).
   Implemented in Stage 1 (`backend/app/models/`).
2. **Inventory layer** (`Product`, `Location`, `QuantityUnit`, stock batches, stock transactions,
   shopping list) — modeled on [Grocy](https://github.com/grocy/grocy)'s domain, scoped down to
   one `household_id` per row instead of Grocy's single global inventory. Planned for Stage 2/3,
   not yet implemented. See `THIRD_PARTY_NOTICES.md` for the MIT attribution this reference
   requires.

Grocy's actual schema was read from its OpenAPI spec (`grocy.openapi.json` in the grocy/grocy
repo, MIT licensed) rather than guessed from its docs, so the mapping below reflects Grocy's real
field names.

## Stage 1 — multi-tenant layer (implemented)

No Grocy equivalent — this is HomeHelper's own tenancy model, specified directly in
`PROJECT_SPEC.md` section 7:

| Model | Purpose |
|---|---|
| `User` | One row per Firebase-authenticated person; created/updated on first request with a valid token. |
| `Household` | The tenant. Owns every inventory row (Stage 2+). |
| `HouseholdMembership` | `(household_id, user_id)` unique pair with a role (`owner`/`admin`/`member`). All authorization is `membership_or_404`, then `role_or_403`. |
| `HouseholdInvitation` | Stores only `token_hash` (SHA-256) — the raw token is returned once, at creation, never persisted or retrievable again. |

## Stage 2 — inventory layer (planned, Grocy-informed)

| HomeHelper (planned) | Grocy field/entity | Notes |
|---|---|---|
| `Location.name`, `.type` | `Location.name` | Grocy's `Location` is global; ours is `household_id`-scoped. |
| `Unit.code/name/factor_to_base` | `QuantityUnit` + `quantity_unit_conversions` | Grocy keeps a base unit per product plus a separate per-product conversion table (`qu_factor_purchase_to_stock`, visible on `ProductDetailsResponse`); our `Product.purchase_to_stock_factor` mirrors that per-product conversion directly. |
| `Product.default_stock_unit_id` | `Product.qu_id_stock` | |
| `Product.default_purchase_unit_id` | `Product.qu_id_purchase` | |
| `Product.purchase_to_stock_factor` | `qu_conversion_factor_purchase_to_stock` (computed, `ProductDetailsResponse`) | Grocy derives this from the conversions table; we plan to store it directly on `Product` per `PROJECT_SPEC.md`, which is a deliberate simplification versus Grocy's more general N:M conversion table. |
| `Product.minimum_stock` | `Product.min_stock_amount` | |
| `Product.target_stock` | *(no Grocy equivalent)* | HomeHelper-specific extension — Grocy only tracks a minimum, not a target-after-purchase. |
| `Product.default_shelf_life_days` | `Product.default_best_before_days` | |
| `Product.preferred_location_id` | `Product.location_id` | |
| `ProductBarcode` | `ProductBarcode` (`product_id`, `barcode`, `qu_id`, `amount`) | `amount` → our `package_quantity`. |
| `StockBatch` | `StockEntry` (`stock_id`, `product_id`, `location_id`, `amount`, `best_before_date`, `purchased_date`, `price`, `open`/`opened_date`) | Grocy's individual stock "entry" is our `StockBatch`. |
| `StockTransaction` | `StockLogEntry` / `StockJournal` (`transaction_type`, `transaction_id`, `correlation_id`) | Grocy's transaction types (`purchase`, `consume`, `inventory-correction`, `product-opened`) map to a superset in `PROJECT_SPEC.md` (`purchase`, `consume`, `adjust_in`, `adjust_out`, `transfer`, `open`, `waste`) — ours is finer-grained (splits Grocy's single `inventory-correction` into `adjust_in`/`adjust_out`, and adds `transfer`/`waste` explicitly). |
| `ShoppingListItem` | `ShoppingListItem` (`shopping_list_id`, `product_id`, `amount`, `note`) | Grocy has one implicit list; ours supports multiple `ShoppingList`s per household with a `status`. |
| FEFO consumption | Grocy's default consume order ("opened first, then first due first, then first in first out" — see `ProductDetailsResponse.current_price` description) | We implement first-expiring-first-out as specified in `PROJECT_SPEC.md` section 8. |

Not carried over from Grocy for the MVP (present in Grocy, out of scope per `PROJECT_SPEC.md`):
chores, batteries, tasks, recipes/meal plan, equipment. These may be revisited post-MVP but are
explicitly excluded from Stages 1–6.

## Migration note: no Firestore involved

`PROJECT_SPEC.md` section 4 describes a Firestore → PostgreSQL migration because it was written
for a different, Firebase/Firestore-backed prototype repository. This repository never used
Firestore for business data (its previous prototype was a Django app on SQLite, dropped entirely —
see the commit that removed `Homehelper/`/`users/`/`db.sqlite3`). There is therefore no Firestore
data to migrate; PostgreSQL is the only datastore from the start, and the one real Django dev
user/group in the old `db.sqlite3` was treated as disposable dev data, not migrated.
