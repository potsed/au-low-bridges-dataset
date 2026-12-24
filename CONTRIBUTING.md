# Contributing to au-low-bridges-dataset

Thank you for helping fill Australia’s low-bridge data gap.

## Ground rules

1. **Do not invent** clearance heights, coordinates, road names, LGAs, or weight limits.
2. Prefer **`null`** or **`"unknown"`** when a value is not published upstream.
3. Every row **must** include:
   - `id`, `lat`, `lng`, `clearanceHeightM`
   - `source`: `{ "name", "url", "retrievedAt" }` (agency/dataset + URL + retrieval date)
4. **Physical roadside signs override** this pack — mention that in clearance-changing PRs.
5. Keep the pack **low-only**: ≤ 4.6 m, or QR published underbridge restrictions.
6. **JSON only** (canonical Truckie wire array + pack document). No parallel thinner schema.

## Adding or updating rows

1. Cite the upstream agency page/dataset and set `source.retrievedAt` to the day you retrieved it (Australia/Brisbane calendar date, `YYYY-MM-DD`).
2. Fill `roadUnder` / `roadOver` / `passage` / `state` / `lga` when the source states them; otherwise leave `null`.
3. De-dupe against existing `id`, `clearanceSourceId`, and ~35 m proximity.
4. Run:

```bash
python3 tools/build_pack.py --truckie /path/to/truckie --nsw-xlsx /path/to/official-tfnsw.xlsx
python3 tools/build_pack.py --keep-existing --vic-json /path/to/height-clearances.json
python3 -m unittest discover -s tests -v
```

5. Bump the pack **semver** in the export tool / manifest for public releases.

## Licensing

- Data: CC BY 4.0 (`LICENSE-DATA`) — attribute this pack **and** upstream agencies.
- Tools/tests: MIT (`LICENSE`).
