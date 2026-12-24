# au-low-bridges-dataset

Open, versioned **Australia low-bridges data pack** — the gap left by the lack of a national downloadable database of known low / restricted underbridges.

This repository is the **canonical source pack for [Truckie](https://github.com/potsed/truckie)** (local-first on device). One schema; no thinner parallel format.

**Canonical format: JSON only.**

Repo: https://github.com/potsed/au-low-bridges-dataset

## Purpose

- Publish cited, machine-readable low-bridge clearances for Australian roads
- Start **AU-first / QLD seed**, honest about coverage gaps
- Let Truckie (and anyone else) refresh from GitHub Release assets without inventing heights

## Coverage (v0.3.0)

**Included**

- QLD TMR Structure Clearances (≤ 4.6 m)
- Brisbane City Council road-restrictions (≤ 4.6 m)
- Queensland Rail SEQ published underbridges (restricted underbridges, including QR 4.6–&lt;5.4 m band)
- Curated BCC Story Bridge (3.8 m) and Victoria Bridge (4.4 m) under clearances
- NSW TfNSW State Roads Vertical Clearances (≤ 4.6 m; CC BY 4.0)
- VIC VicRoads / DTP Height Clearances (`HV_MIN` as published, ≤ 4.6 m)

**Gaps (documented, not invented)**

- Other states/territories — TBD (WA, SA, TAS, NT, ACT)
- NSW regional/local roads largely absent from the TfNSW State Roads file
- [NHVR National Network Map](https://maps.nhvr.gov.au/) is authoritative for networks/routing layers but is **not** a downloadable national CSV of every low bridge
- `lga` and `weightRestriction` are `null` in this seed (upstream extracts omit them)

**Low-only semantics:** published clearance **≤ 4.6 m**, or Queensland Rail published underbridge restrictions. Rows without a published height are **out of this pack**.

## Disclaimer (read this)

**Physical roadside signs always override this pack.** Digital clearances can lag reality (e.g. after resurfacing). This is not a permit, not legal advice, and not a substitute for observing W5-8 / height signage on the road.

## Schema (Truckie source pack)

Required on every row:

| Field | Notes |
| --- | --- |
| `id` | Stable pack id |
| `lat` / `lng` | WGS84 |
| `clearanceHeightM` | Published signed road vertical clearance (metres) — **required** |
| `source` | **Required** object: `{ "name", "url", "retrievedAt" }` (agency/dataset + URL + ISO date) |

Include where known (else `null` / `"unknown"` — **never invent**):

| Field | Notes |
| --- | --- |
| `name` | Structure / bridge name |
| `roadUnder` | Road going under (height-restricted path) |
| `roadOver` | Road / feature going over |
| `passage` | `under` \| `over` \| `both` \| `unknown` |
| `state` | e.g. `QLD` |
| `lga` | Local government area |
| `clearanceStatus` | Prefer `verified` for seed rows |
| `clearanceSourceId` / `clearanceProvider` | Upstream id / provider wire name |
| `weightRestriction` | Optional weight/load note |
| `signageNote` | Optional driver note |

JSON Schema: [`schema/bridge.schema.json`](schema/bridge.schema.json), pack wrapper [`schema/pack.schema.json`](schema/pack.schema.json).

### Files

| Path | Role |
| --- | --- |
| `data/bridges.json` | **Canonical Truckie wire array** (primary download) |
| `data/pack.json` | Manifest + bridges document |
| `data/manifest.json` | Manifest only |
| `data/bridges.geojson` | Same rows as GeoJSON FeatureCollection |
| `dist/au-low-bridges-0.3.0.json` | Release-shaped copy of `bridges.json` |

## Cite upstream sources

Always credit the agency dataset, not only this pack. Changes were made to the source dataset.

1. [Structure clearances - Queensland](https://www.data.qld.gov.au/dataset/structure-clearances-queensland) (retrieved 2026-11-23)  
   © State of Queensland (Transport and Main Roads), 2025  
   Creative Commons Attribution 3.0 — https://creativecommons.org/licenses/by/3.0/au/
2. [Road height restrictions — Brisbane City Council](https://data.brisbane.qld.gov.au/explore/dataset/road-restrictions/) (retrieved 2026-11-23)  
   © Brisbane City Council 2021  
   CC BY 4.0 — https://creativecommons.org/licenses/by/4.0/  
   The low clearance height restrictions information given is correct and current to the best of our knowledge, but we do not guarantee accuracy.  
   Brisbane City Council does not guarantee that the information posted is always current or correct.
3. [Low rail bridges in South East Queensland](https://www.queenslandrail.com.au/forcustomers/safetysecurity/railbridges) (retrieved 2026-11-23)  
   Copyright of all materials presented on Queensland Rail websites including source codes, content and artwork, except for material produced by others and reproduced with permission, is vested in Queensland Rail.  
   https://www.queenslandrail.com.au/aboutus/legal/copyright
4. [NSW State Roads Vertical Clearances](https://opendata.transport.nsw.gov.au/dataset/nsw-state-roads-vertical-clearances) (retrieved 2026-12-24)  
   © State of New South Wales (Transport for NSW)  
   Creative Commons Attribution 4.0 — https://creativecommons.org/licenses/by/4.0/  
   The NSW State Roads Vertical Clearances dataset available on or from this website is intended as a general reference source and provided for information purposes only. Information, data and advice on this website is provided on the basis that site users are responsible for assessing the relevance and accuracy of its content. We make no representations, express or implied, as to the accuracy, currency or usefulness of the content of, or data available, on this site. Transport for NSW and the NSW Government accept no liability to any person for the information, data or advice (or the use of such information, data or advice) which is provided on this website or incorporated into it by reference.
5. [Height Clearances](https://services2.arcgis.com/18ajPSI0b3ppsmMt/ArcGIS/rest/services/Height_Clearances/FeatureServer/0) (retrieved 2026-12-24)  
   Acknowledge VicRoads as the copyright owner.

Pack licence for **data**: [CC BY 4.0](LICENSE-DATA). **Tooling** (`tools/`, tests): [MIT](LICENSE). Upstream licences still apply.

## Versions & releases

- Pack versions are **semver** (`0.1.0`, …)
- Publish downloadable artifacts via **GitHub Releases** (attach `dist/au-low-bridges-<version>.json`)
- Truckie refreshes **local-first**: keep on device; download only when a newer pack version is advertised

## Build / validate

```bash
python3 tools/export_from_truckie.py --truckie /path/to/truckie
python3 tools/build_pack.py --truckie /path/to/truckie --nsw-xlsx /path/to/nsw-state-roads-vertical-clearances-october-2026.xlsx
python3 tools/build_pack.py --keep-existing --vic-json /path/to/height-clearances.json
python3 -m unittest discover -s tests -v
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Rules of thumb:

- Never invent clearances, road names, LGAs, or weights
- Prefer `null` / `"unknown"` when upstream does not publish a value
- Every row needs `source.name`, `source.url`, and `source.retrievedAt`
- Roadside signs override digital data — say so in PRs that change clearances

## Related

- Truckie app: https://github.com/potsed/truckie
- Project source index (internal): AU bridge data sources doc in the Truckie project store
