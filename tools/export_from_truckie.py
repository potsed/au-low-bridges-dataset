#!/usr/bin/env python3
"""Export / normalize Truckie QLD verified rows into the AU low-bridges source pack.

ATNA-50 — one schema shared with Truckie. Required: id, lat, lng, clearanceHeightM,
source{name,url,retrievedAt}. Prefer null over inventing. De-dupe by id / source id / ~35 m.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

from attributions import ATTRIBUTIONS

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TRUCKIE = Path(__file__).resolve().parents[2] / "truckie"
RETRIEVED = "2026-11-23"
DEDUP_METRES = 35.0
LOW_MAX_M = 4.6
# First public OSS release (v0.1.0). Truckie treats non-sample remotes as
# replacing bootstrap "-sample" stamps regardless of numeric order.
PACK_VERSION = "0.1.0"

TMR_NAME = "TMR Structure Clearances in Queensland"
TMR_URL = "https://www.data.qld.gov.au/dataset/structure-clearances-queensland"
BCC_NAME = "Brisbane City Council Open Data — Road height restrictions"
BCC_URL = "https://data.brisbane.qld.gov.au/explore/dataset/road-restrictions/"
QR_NAME = "Queensland Rail — Low rail bridges in South East Queensland"
QR_URL = "https://www.queenslandrail.com.au/forcustomers/safetysecurity/railbridges"

SOURCES = {
    "tmr_structure_clearances": {"name": TMR_NAME, "url": TMR_URL},
    "bcc_road_restrictions": {"name": BCC_NAME, "url": BCC_URL},
    "queensland_rail": {"name": QR_NAME, "url": QR_URL},
}


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6_371_000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def title_road(raw: str | None) -> str | None:
    if not raw or not str(raw).strip():
        return None
    return " ".join(str(raw).strip().split()).title()


def tmr_road_pair(structure_name: str, on_roads: str | None, over_roads: str | None) -> tuple[str | None, str | None]:
    """Derive roadUnder / roadOver from TMR on_roads / over_roads.

    Vertical clearance applies to the road vehicles travel under the structure.
    Underpass/subway → prefer on_roads as under; overpass/flyover → prefer over_roads
    as under (deck road is on_roads). Prefer null over inventing when both missing.
    """
    on_r = title_road(on_roads)
    over_r = title_road(over_roads)
    name_l = (structure_name or "").lower()
    if on_r and over_r and on_r == over_r:
        return on_r, None
    if any(k in name_l for k in ("overpass", "flyover", "overbridge")):
        under, over = (over_r or on_r), (on_r if over_r else None)
    elif any(k in name_l for k in ("underpass", "subway", "under bridge")):
        under, over = (on_r or over_r), (over_r if on_r else None)
    else:
        under, over = (on_r or over_r), (over_r if on_r and over_r and over_r != on_r else None)
    if under and over and under == over:
        over = None
    return under, over


def bcc_road_under(description: str) -> str | None:
    m = re.match(r"(.+?)\s+under\s+(.+)", description.strip(), flags=re.IGNORECASE)
    if not m:
        return None
    return m.group(1).strip() or None


def qr_road_under(name: str) -> str | None:
    # "Racecourse Road (Ascot)" → Racecourse Road
    base = name.split("(")[0].strip()
    return base or None


def load_tmr_index(truckie: Path) -> dict[str, dict]:
    raw_dir = truckie / "tools" / "qld-clearances"
    index: dict[str, dict] = {}
    for fname in ("tmr_lt_4_6.json", "tmr_4_6_to_5_4.json"):
        path = raw_dir / fname
        if not path.is_file():
            continue
        for row in json.loads(path.read_text()):
            sid = str(row.get("structure_id") or "").strip()
            if sid:
                index[sid] = row
                index[f"TMR-{sid}"] = row
    return index


def load_bcc_index(truckie: Path) -> dict[str, dict]:
    path = truckie / "tools" / "qld-clearances" / "bcc_road_restrictions.json"
    if not path.is_file():
        return {}
    return {
        (r.get("restriction_id") or "").strip(): r
        for r in json.loads(path.read_text())
        if (r.get("restriction_id") or "").strip()
    }


def is_low_row(row: dict) -> bool:
    height = row.get("clearanceHeightM")
    if height is None:
        return False
    try:
        h = float(height)
    except (TypeError, ValueError):
        return False
    if h <= 0:
        return False
    provider = row.get("clearanceProvider")
    # QR published underbridges qualify even in 4.6–<5.4 band (restricted underbridges).
    if provider == "queensland_rail":
        return h < 5.4
    return h <= LOW_MAX_M


def passage_for(row: dict) -> str:
    explicit = (row.get("passage") or "").strip().lower()
    if explicit in {"under", "over", "both", "unknown"}:
        return explicit
    provider = row.get("clearanceProvider")
    id_l = (row.get("id") or "").lower()
    if provider in SOURCES or id_l.startswith(("qld-qr-", "qld-tmr-", "qld-bcc-")):
        return "under"
    if "story-bridge" in id_l or "victoria-bridge" in id_l:
        return "both"
    return "unknown"


def source_for(row: dict) -> dict | None:
    provider = row.get("clearanceProvider")
    if provider in SOURCES:
        meta = SOURCES[provider]
        retrieved = row.get("clearanceRetrievedAt") or RETRIEVED
        return {"name": meta["name"], "url": meta["url"], "retrievedAt": retrieved}
    # CBD curated samples citing BCC
    id_l = (row.get("id") or "").lower()
    if "story-bridge" in id_l or "victoria-bridge" in id_l:
        return {
            "name": BCC_NAME,
            "url": BCC_URL,
            "retrievedAt": row.get("clearanceRetrievedAt") or RETRIEVED,
        }
    return None


def enrich_roads(row: dict, tmr: dict[str, dict], bcc: dict[str, dict]) -> tuple[str | None, str | None]:
    provider = row.get("clearanceProvider")
    sid = row.get("clearanceSourceId")
    name = row.get("name") or ""
    if provider == "tmr_structure_clearances" and sid:
        raw = tmr.get(sid) or tmr.get(str(sid).removeprefix("TMR-"))
        if raw:
            return tmr_road_pair(
                raw.get("structure_name") or name,
                raw.get("on_roads"),
                raw.get("over_roads"),
            )
    if provider == "bcc_road_restrictions" and sid and sid in bcc:
        return bcc_road_under(bcc[sid].get("description") or name), None
    if provider == "queensland_rail":
        return qr_road_under(name), None
    # Curated Story / Victoria samples — road under from published description text.
    id_l = (row.get("id") or "").lower()
    if "story-bridge" in id_l:
        return "Kerbside Lane (Bradfield Highway / Story Bridge)", "Story Bridge deck"
    if "victoria-bridge" in id_l:
        return "South-East Arterial Road", "Victoria Bridge deck"
    under = bcc_road_under(name)
    return under, None


def structure_name(row: dict, tmr: dict[str, dict]) -> str | None:
    provider = row.get("clearanceProvider")
    sid = row.get("clearanceSourceId")
    if provider == "tmr_structure_clearances" and sid:
        raw = tmr.get(sid) or tmr.get(str(sid).removeprefix("TMR-"))
        if raw and raw.get("structure_name"):
            return str(raw["structure_name"]).strip()
    name = (row.get("name") or "").strip()
    # Strip parenthetical road suffixes from TMR labels when raw missing.
    if provider == "tmr_structure_clearances" and " (" in name:
        return name.split(" (")[0].strip() or name
    return name or None


def normalize_row(row: dict, tmr: dict[str, dict], bcc: dict[str, dict]) -> dict | None:
    if row.get("clearanceStatus") == "not_applicable":
        return None
    if not is_low_row(row):
        return None
    source = source_for(row)
    if source is None:
        return None
    height = float(row["clearanceHeightM"])
    lat = float(row["lat"])
    lng = float(row["lng"])
    road_under, road_over = enrich_roads(row, tmr, bcc)
    out = {
        "id": row["id"],
        "name": structure_name(row, tmr),
        "lat": lat,
        "lng": lng,
        "state": "QLD",
        "lga": None,  # not in upstream extracts — do not invent
        "roadUnder": road_under,
        "roadOver": road_over,
        "clearanceHeightM": height,
        "passage": passage_for(row),
        "clearanceStatus": "verified",
        "clearanceSourceId": row.get("clearanceSourceId"),
        "clearanceProvider": row.get("clearanceProvider"),
        "weightRestriction": None,  # not published in seed sources
        "signageNote": (
            "Physical roadside signs override this pack. "
            "Digital clearances can lag reality (e.g. after resurfacing)."
        ),
        "source": source,
    }
    return out


def dedupe(rows: list[dict]) -> list[dict]:
    out: list[dict] = []
    seen_ids: set[str] = set()
    seen_source: set[str] = set()

    def near(lat: float, lng: float) -> bool:
        for existing in out:
            if haversine_m(lat, lng, existing["lat"], existing["lng"]) < DEDUP_METRES:
                return True
        return False

    for row in rows:
        if row["id"] in seen_ids:
            continue
        sid = row.get("clearanceSourceId")
        if sid and sid in seen_source:
            continue
        if near(row["lat"], row["lng"]):
            continue
        seen_ids.add(row["id"])
        if sid:
            seen_source.add(sid)
        out.append(row)
    return out


def to_geojson(bridges: list[dict]) -> dict:
    features = []
    for b in bridges:
        props = {k: v for k, v in b.items() if k not in {"lat", "lng"}}
        features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [b["lng"], b["lat"]]},
                "properties": props,
            }
        )
    return {"type": "FeatureCollection", "features": features}


def truckie_array(bridges: list[dict]) -> list[dict]:
    """Wire shape Truckie CachedBridgePackRepository / BridgeMarkersCatalog parse."""
    out = []
    for b in bridges:
        row = {
            "id": b["id"],
            "name": b.get("name") or b["id"],
            "lat": b["lat"],
            "lng": b["lng"],
            "state": b.get("state"),
            "lga": b.get("lga"),
            "roadUnder": b.get("roadUnder"),
            "roadOver": b.get("roadOver"),
            "clearanceHeightM": b["clearanceHeightM"],
            "passage": b.get("passage") or "unknown",
            "clearanceStatus": b.get("clearanceStatus") or "verified",
            "clearanceSourceId": b.get("clearanceSourceId"),
            "clearanceProvider": b.get("clearanceProvider"),
            "weightRestriction": b.get("weightRestriction"),
            "signageNote": b.get("signageNote"),
            "source": b["source"],
            # Legacy mirrors so older parsers still see source text + retrieved date.
            "clearanceSource": f"{b['source']['name']} — {b['source']['url']}",
            "clearanceRetrievedAt": b["source"]["retrievedAt"],
        }
        out.append(row)
    return out


def build(truckie: Path) -> tuple[dict, list[dict], dict]:
    asset = truckie / "app/src/main/assets/bridges/au_sample_bridges.json"
    if not asset.is_file():
        raise SystemExit(f"Truckie asset missing: {asset}")
    raw_rows = json.loads(asset.read_text())
    tmr = load_tmr_index(truckie)
    bcc = load_bcc_index(truckie)
    normalized = []
    for row in raw_rows:
        n = normalize_row(row, tmr, bcc)
        if n:
            normalized.append(n)
    bridges = dedupe(normalized)
    bridges.sort(key=lambda b: (b.get("state") or "", b.get("roadUnder") or "", b["id"]))

    manifest = {
        "region": "AU",
        "version": PACK_VERSION,
        "pack": "au-low-bridges-qld-seed",
        "lowOnly": True,
        "lowClearanceMaxM": LOW_MAX_M,
        "retrievedAt": RETRIEVED,
        "downloadUrl": None,
        "coverage": {
            "included": [
                "QLD TMR Structure Clearances (≤4.6 m)",
                "QLD Brisbane City Council road-restrictions (≤4.6 m)",
                "Queensland Rail SEQ low / restricted underbridges (published clearances)",
                "Curated BCC Story Bridge (3.8 m) + Victoria Bridge (4.4 m) under clearances",
            ],
            "gaps": [
                "Other Australian states/territories — TBD (NSW, VIC, WA, SA, TAS, NT, ACT)",
                "NHVR National Network Map is authoritative for networks but is not a downloadable national CSV of every low bridge",
                "LGA not populated in v0.1.0 seed (upstream extracts omit it — left null)",
                "Weight/load restrictions not in this seed (null unless a future source publishes them)",
                "TMR 4.6–<5.4 m non-QR rows excluded from low-only pack (not ≤4.6 m)",
            ],
        },
        "clearancePolicy": (
            "Use only published signed road vertical clearances. clearanceHeightM is required. "
            "Source (agency/dataset name + URL + retrievedAt) is required. "
            "Prefer null/unknown for roadUnder, roadOver, LGA, weightRestriction when not published — never invent. "
            "Physical roadside signs always override this pack. "
            "Low-only: ≤4.6 m, or Queensland Rail published underbridge restrictions. "
            "Passage: OK to drive over a low bridge deck; not OK to drive under when clearance conflicts."
        ),
        "attributions": [
            row for row in ATTRIBUTIONS if row["id"] != "tfnsw-state-roads-vertical-clearances"
        ],
    }
    pack_doc = {"manifest": manifest, "bridges": bridges}
    return pack_doc, truckie_array(bridges), to_geojson(bridges)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--truckie", type=Path, default=DEFAULT_TRUCKIE)
    parser.add_argument("--out-dir", type=Path, default=ROOT / "data")
    args = parser.parse_args()

    pack_doc, truckie_rows, geojson = build(args.truckie)
    out = args.out_dir
    out.mkdir(parents=True, exist_ok=True)
    dist = ROOT / "dist"
    dist.mkdir(parents=True, exist_ok=True)

    (out / "pack.json").write_text(json.dumps(pack_doc, indent=2, ensure_ascii=False) + "\n")
    (out / "bridges.json").write_text(json.dumps(truckie_rows, indent=2, ensure_ascii=False) + "\n")
    (out / "bridges.geojson").write_text(json.dumps(geojson, indent=2, ensure_ascii=False) + "\n")
    (out / "manifest.json").write_text(
        json.dumps(pack_doc["manifest"], indent=2, ensure_ascii=False) + "\n"
    )

    # Release-shaped copies
    version = pack_doc["manifest"]["version"]
    (dist / f"au-low-bridges-{version}.json").write_text(
        json.dumps(truckie_rows, indent=2, ensure_ascii=False) + "\n"
    )
    (dist / f"au-low-bridges-{version}.geojson").write_text(
        json.dumps(geojson, indent=2, ensure_ascii=False) + "\n"
    )
    (dist / f"au-low-bridges-{version}.pack.json").write_text(
        json.dumps(pack_doc, indent=2, ensure_ascii=False) + "\n"
    )

    missing_road = sum(1 for b in pack_doc["bridges"] if not b.get("roadUnder"))
    print(
        f"Wrote {len(pack_doc['bridges'])} bridges (v{version}); "
        f"roadUnder unknown: {missing_road}",
        file=sys.stderr,
    )


if __name__ == "__main__":
    main()
