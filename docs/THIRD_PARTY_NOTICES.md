# Third-party notices

## Grocy (domain model reference)

HomeHelper's inventory domain model (`Product`, `Location`, `QuantityUnit`, stock batches, the
immutable stock transaction log, min-stock-triggered shopping list generation) is modeled after
[Grocy](https://github.com/grocy/grocy)'s data model, as directed by `docs/PROJECT_SPEC.md`. No
Grocy source code (PHP) is copied into this repository — only the shape of its domain concepts
(entities, fields, relationships) as documented in its OpenAPI specification
(`grocy.openapi.json`) was used as a reference while designing the SQLAlchemy models in
`backend/app/models/`. See `docs/DOMAIN_MODEL.md` for the field-level mapping.

Grocy is licensed under the MIT License:

```
MIT License

Copyright (c) 2017-2026 Bernd Bestel (https://berrnd.de)

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

Per `docs/PROJECT_SPEC.md`, Grocy's name, logo, and other graphical assets must not be used
anywhere in HomeHelper.

## Open Food Facts (planned, Stage 4)

Not yet integrated. When `ProductCatalogProvider`'s Open Food Facts implementation is added
(Stage 4), its attribution and license requirements (ODbL for data, database contents license)
must be added here and surfaced in the app per Open Food Facts' license terms.

## AGPL/GPL projects referenced as product inspiration only

KitchenOwl, Mealie, and similar projects are used only as product/UX references per
`docs/PROJECT_SPEC.md`. No source code from AGPL/GPL-licensed projects is used in this repository.
