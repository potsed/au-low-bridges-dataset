#!/usr/bin/env python3
"""Build the AU low-bridges pack: QLD sources already in Truckie + NSW TfNSW.

JSON only. Never invent clearances. Physical roadside signs override this pack.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from export_from_truckie import (
    DEDUP_METRES,
    LOW_MAX_M,
    build as build_qld_from_truckie,
    dedupe,
    to_geojson,
    truckie_array,
)
from attributions import ATTRIBUTIONS
from nsw_tfnsw import NSW_DOWNLOAD_URL, NSW_RETRIEVED_AT, load_nsw_low_rows

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TRUCKIE = Path(__file__).resolve().parents[2] / "truckie"
PACK_VERSION = "0.2.0"
PACK_ID = "au-low-bridges-qld-nsw"
QLD_RETRIEVED_AT = "2026-11-23"
DOWNLOAD_URL = (
    "https://github.com/potsed/au-low-bridges-dataset/releases/download/"
    f"v{PACK_VERSION}/au-low-bridges-{PACK_VERSION}.json"
)


def merge_rows(qld_rows: list[dict], nsw_rows: list[dict]) -> list[dict]:
    """QLD keeps ~35 m de-dupe. NSW keeps one row per bridge+road (same point, different under-roads)."""
    qld = dedupe(qld_rows)
    seen_ids = {row["id"] for row in qld}
    nsw: list[dict] = []
    for row in nsw_rows:
        if row["id"] in seen_ids:
            continue
        seen_ids.add(row["id"])
        nsw.append(row)
    bridges = qld + nsw
    bridges.sort(key=lambda b: (b.get("state") or "", b.get("roadUnder") or "", b["id"]))
    return bridges


def manifest_for(bridges: list[dict]) -> dict:
    qld = sum(1 for b in bridges if b.get("state") == "QLD")
    nsw = sum(1 for b in bridges if b.get("state") == "NSW")
    return {
        "region": "AU",
        "version": PACK_VERSION,
        "pack": PACK_ID,
        "lowOnly": True,
        "lowClearanceMaxM": LOW_MAX_M,
        "retrievedAt": NSW_RETRIEVED_AT,
        "downloadUrl": DOWNLOAD_URL,
        "coverage": {
            "included": [
                "QLD TMR Structure Clearances (≤4.6 m)",
                "QLD Brisbane City Council road-restrictions (≤4.6 m)",
                "Queensland Rail SEQ low / restricted underbridges (published clearances)",
                "Curated BCC Story Bridge (3.8 m) + Victoria Bridge (4.4 m) under clearances",
                "NSW TfNSW State Roads Vertical Clearances (≤4.6 m, CC BY 4.0)",
            ],
            "gaps": [
                "Other Australian states/territories — TBD (VIC, WA, SA, TAS, NT, ACT)",
                "NSW regional/local roads largely absent from the TfNSW State Roads file",
                "NHVR National Network Map is authoritative for networks but is not a downloadable national CSV of every low bridge",
                "LGA not populated (upstream extracts omit it — left null)",
                "Weight/load restrictions not in these sources (null unless a future source publishes them)",
                "TMR 4.6–<5.4 m non-QR rows excluded from low-only pack (not ≤4.6 m)",
                f"QLD rows retrieved {QLD_RETRIEVED_AT}; NSW rows retrieved {NSW_RETRIEVED_AT}",
                f"Counts this build: QLD {qld}, NSW {nsw}",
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
        "attributions": ATTRIBUTIONS,
    }


def write_outputs(bridges: list[dict], out_dir: Path, dist_dir: Path) -> dict:
    pack_doc = {"manifest": manifest_for(bridges), "bridges": bridges}
    truckie_rows = truckie_array(bridges)
    geojson = to_geojson(bridges)
    out_dir.mkdir(parents=True, exist_ok=True)
    dist_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "pack.json").write_text(json.dumps(pack_doc, indent=2, ensure_ascii=False) + "\n")
    (out_dir / "bridges.json").write_text(
        json.dumps(truckie_rows, indent=2, ensure_ascii=False) + "\n"
    )
    (out_dir / "bridges.geojson").write_text(
        json.dumps(geojson, indent=2, ensure_ascii=False) + "\n"
    )
    (out_dir / "manifest.json").write_text(
        json.dumps(pack_doc["manifest"], indent=2, ensure_ascii=False) + "\n"
    )
    version = pack_doc["manifest"]["version"]
    (dist_dir / f"au-low-bridges-{version}.json").write_text(
        json.dumps(truckie_rows, indent=2, ensure_ascii=False) + "\n"
    )
    (dist_dir / f"au-low-bridges-{version}.geojson").write_text(
        json.dumps(geojson, indent=2, ensure_ascii=False) + "\n"
    )
    (dist_dir / f"au-low-bridges-{version}.pack.json").write_text(
        json.dumps(pack_doc, indent=2, ensure_ascii=False) + "\n"
    )
    return pack_doc


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--truckie", type=Path, default=DEFAULT_TRUCKIE)
    parser.add_argument("--nsw-xlsx", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, default=ROOT / "data")
    args = parser.parse_args()

    qld_doc, _, _ = build_qld_from_truckie(args.truckie)
    nsw_rows = load_nsw_low_rows(args.nsw_xlsx)
    bridges = merge_rows(qld_doc["bridges"], nsw_rows)
    pack_doc = write_outputs(bridges, args.out_dir, ROOT / "dist")
    qld = sum(1 for b in bridges if b.get("state") == "QLD")
    nsw = sum(1 for b in bridges if b.get("state") == "NSW")
    print(
        f"Wrote {len(bridges)} bridges (v{PACK_VERSION}); QLD {qld}; NSW {nsw}; "
        f"dedupe {DEDUP_METRES} m; NSW source {NSW_DOWNLOAD_URL}",
        file=sys.stderr,
    )
    _ = pack_doc


if __name__ == "__main__":
    main()
