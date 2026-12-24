#!/usr/bin/env python3
"""TDD: NSW TfNSW State Roads Vertical Clearances → pack schema.

Tiny fixtures only — never the full official workbook.
Never invent clearances, names, or road labels.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
sys.path.insert(0, str(TOOLS))

from nsw_tfnsw import (  # noqa: E402
    NSW_PROVIDER,
    NSW_RETRIEVED_AT,
    NSW_SOURCE_NAME,
    NSW_SOURCE_URL,
    normalize_nsw_row,
    nsw_pack_id,
    published_clearance_m,
)


def sample_row(**overrides: object) -> dict:
    row = {
        "BRIDGE_NUMBER": "29",
        "DESCRIPTION_TYPE": "ST.TRUSS BRIDGE",
        "DESCRIPTION_OVER": "OVER GEORGE'S RIVER",
        "DESCRIPTION_AT": "AT SYLVANIA",
        "BRIDGE_NAME": "TOM UGLY'S BR., N/B",
        "Region": "SYDNEY REGION",
        "LONGITUDE": "151.1145",
        "LATITUDE": "-34.0011",
        "RD_NO": "0000001",
        "MinOfCLEARANCE_HEIGHT": "4.56",
    }
    row.update(overrides)
    return row


class NswTfnswNormalizeTests(unittest.TestCase):
    def test_pack_id_includes_bridge_number_and_road(self) -> None:
        self.assertEqual(nsw_pack_id("29", "0000001"), "NSW_TFNSW_29_0000001")

    def test_published_clearance_rounds_excel_float_artifact(self) -> None:
        self.assertEqual(published_clearance_m("4.5599999999999996"), 4.56)
        self.assertEqual(published_clearance_m(4.1), 4.1)

    def test_rejects_missing_or_non_positive_height(self) -> None:
        self.assertIsNone(published_clearance_m(None))
        self.assertIsNone(published_clearance_m(""))
        self.assertIsNone(published_clearance_m("0"))
        self.assertIsNone(normalize_nsw_row(sample_row(MinOfCLEARANCE_HEIGHT=None), {}))

    def test_low_row_maps_required_schema_without_inventing(self) -> None:
        roads = {"1": "PRINCES HIGHWAY"}
        out = normalize_nsw_row(sample_row(), roads)
        assert out is not None
        self.assertEqual(out["id"], "NSW_TFNSW_29_0000001")
        self.assertEqual(out["name"], "TOM UGLY'S BR., N/B")
        self.assertEqual(out["lat"], -34.0011)
        self.assertEqual(out["lng"], 151.1145)
        self.assertEqual(out["clearanceHeightM"], 4.56)
        self.assertEqual(out["state"], "NSW")
        self.assertIsNone(out["lga"])
        self.assertEqual(out["roadUnder"], "Princes Highway")
        self.assertEqual(out["roadOver"], "OVER GEORGE'S RIVER")
        self.assertEqual(out["passage"], "under")
        self.assertEqual(out["clearanceProvider"], NSW_PROVIDER)
        self.assertEqual(out["clearanceSourceId"], "29/0000001")
        self.assertIsNone(out["weightRestriction"])
        self.assertEqual(out["source"]["name"], NSW_SOURCE_NAME)
        self.assertEqual(out["source"]["url"], NSW_SOURCE_URL)
        self.assertEqual(out["source"]["retrievedAt"], NSW_RETRIEVED_AT)

    def test_empty_bridge_name_uses_published_description_type(self) -> None:
        out = normalize_nsw_row(sample_row(BRIDGE_NAME=""), {})
        assert out is not None
        self.assertEqual(out["name"], "ST.TRUSS BRIDGE")

    def test_unknown_road_number_leaves_road_under_null(self) -> None:
        out = normalize_nsw_row(sample_row(RD_NO="0000999"), {"1": "PRINCES HIGHWAY"})
        assert out is not None
        self.assertIsNone(out["roadUnder"])

    def test_height_above_low_threshold_is_excluded(self) -> None:
        self.assertIsNone(normalize_nsw_row(sample_row(MinOfCLEARANCE_HEIGHT="4.77"), {}))

    def test_missing_coordinates_are_excluded(self) -> None:
        self.assertIsNone(normalize_nsw_row(sample_row(LATITUDE="", LONGITUDE=""), {}))


if __name__ == "__main__":
    unittest.main()
