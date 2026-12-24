#!/usr/bin/env python3
"""TDD: VicRoads / DTP Height Clearances → pack schema.

Tiny fixtures only — never the full FeatureServer download.
Never invent clearances. Use HV_MIN as published. Do not substitute directional values.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
sys.path.insert(0, str(TOOLS))

from vic_height_clearances import (  # noqa: E402
    VIC_PROVIDER,
    VIC_RETRIEVED_AT,
    VIC_SOURCE_NAME,
    VIC_SOURCE_URL,
    feature_coords,
    normalize_vic_feature,
    published_clearance_m,
    vic_pack_id,
)


def sample_feature(**attr_overrides: object) -> dict:
    attributes = {
        "OBJECTID": 1,
        "STRUCTURE_ID": "SN8922",
        "ROAD_NAME": "ALBERT RD",
        "STRUCTURE_TYPE": "RAIL",
        "LATITUDE": -37.841982,
        "LONGITUDE": 144.95955,
        "HV_NB": "N/A",
        "HV_SB": "N/A",
        "HV_EB": "3.7",
        "HV_WB": "4",
        "HV_MIN": 3.7,
        "HV_Fwd": "4",
        "HV_Rev": "3.7",
        "HV_CATEGORIES": "Height clearance < 4.3 metres",
    }
    attributes.update(attr_overrides)
    return {
        "attributes": attributes,
        "geometry": {"x": 144.95954999980162, "y": -37.84198199981109},
    }


class VicHeightClearanceNormalizeTests(unittest.TestCase):
    def test_pack_id_uses_objectid(self) -> None:
        self.assertEqual(vic_pack_id(1), "VIC_DTP_HC_1")

    def test_published_hv_min_is_kept_as_provided(self) -> None:
        self.assertEqual(published_clearance_m(3.7), 3.7)
        self.assertEqual(published_clearance_m(4), 4)
        self.assertEqual(published_clearance_m(4.6), 4.6)

    def test_rejects_missing_or_non_positive_height(self) -> None:
        self.assertIsNone(published_clearance_m(None))
        self.assertIsNone(published_clearance_m(""))
        self.assertIsNone(published_clearance_m(0))
        self.assertIsNone(normalize_vic_feature(sample_feature(HV_MIN=None)))

    def test_low_row_maps_required_schema_without_changing_height(self) -> None:
        out = normalize_vic_feature(sample_feature())
        assert out is not None
        self.assertEqual(out["id"], "VIC_DTP_HC_1")
        self.assertIsNone(out["name"])
        self.assertEqual(out["lat"], -37.841982)
        self.assertEqual(out["lng"], 144.95955)
        self.assertEqual(out["clearanceHeightM"], 3.7)
        self.assertEqual(out["state"], "VIC")
        self.assertIsNone(out["lga"])
        self.assertEqual(out["roadUnder"], "ALBERT RD")
        self.assertEqual(out["roadOver"], "RAIL")
        self.assertEqual(out["passage"], "under")
        self.assertEqual(out["clearanceProvider"], VIC_PROVIDER)
        self.assertEqual(out["clearanceSourceId"], "1")
        self.assertIsNone(out["weightRestriction"])
        self.assertEqual(out["source"]["name"], VIC_SOURCE_NAME)
        self.assertEqual(out["source"]["url"], VIC_SOURCE_URL)
        self.assertEqual(out["source"]["retrievedAt"], VIC_RETRIEVED_AT)
        self.assertIn("VicRoads", out["source"]["name"])
        self.assertIn("DTP", out["source"]["name"])

    def test_hv_min_is_not_replaced_by_a_lower_directional_value(self) -> None:
        out = normalize_vic_feature(
            sample_feature(
                OBJECTID=45,
                STRUCTURE_ID="LOCAL STRUCTURE",
                ROAD_NAME="KILMORE EAST ROAD",
                STRUCTURE_TYPE=None,
                LATITUDE=-37.28651,
                LONGITUDE=145.05514,
                HV_MIN=3.5,
                HV_Fwd="3.3",
                HV_Rev="3.5",
            )
        )
        assert out is not None
        self.assertEqual(out["clearanceHeightM"], 3.5)
        self.assertNotEqual(out["clearanceHeightM"], 3.3)

    def test_height_above_low_threshold_is_excluded(self) -> None:
        self.assertIsNone(normalize_vic_feature(sample_feature(HV_MIN=4.9)))

    def test_published_latitude_longitude_are_preferred(self) -> None:
        feature = sample_feature()
        lat, lng = feature_coords(feature)
        self.assertEqual(lat, -37.841982)
        self.assertEqual(lng, 144.95955)

    def test_missing_attribute_coords_use_official_geometry(self) -> None:
        feature = sample_feature(
            OBJECTID=290,
            STRUCTURE_ID=None,
            ROAD_NAME="MUMMUM MULLUM TUNNEL",
            STRUCTURE_TYPE=None,
            LATITUDE=None,
            LONGITUDE=None,
            HV_MIN=4.6,
        )
        feature["geometry"] = {"x": 145.20448285662397, "y": -37.80446183327601}
        out = normalize_vic_feature(feature)
        assert out is not None
        self.assertEqual(out["lat"], -37.80446183327601)
        self.assertEqual(out["lng"], 145.20448285662397)
        self.assertEqual(out["clearanceHeightM"], 4.6)
        self.assertIsNone(out["roadOver"])

    def test_zero_attribute_coords_use_official_geometry(self) -> None:
        feature = sample_feature(
            OBJECTID=39,
            STRUCTURE_ID=None,
            ROAD_NAME="EAST STREET",
            STRUCTURE_TYPE=None,
            LATITUDE=0,
            LONGITUDE=0,
            HV_MIN=3.7,
        )
        feature["geometry"] = {"x": 144.15553684934434, "y": -37.34334466415224}
        out = normalize_vic_feature(feature)
        assert out is not None
        self.assertEqual(out["lat"], -37.34334466415224)
        self.assertEqual(out["lng"], 144.15553684934434)

    def test_missing_coordinates_are_excluded(self) -> None:
        feature = sample_feature(LATITUDE=None, LONGITUDE=None)
        feature["geometry"] = None
        self.assertIsNone(normalize_vic_feature(feature))

    def test_placeholder_structure_id_is_not_used_as_name(self) -> None:
        out = normalize_vic_feature(sample_feature(STRUCTURE_ID="N/A"))
        assert out is not None
        self.assertIsNone(out["name"])


class VicMergePreservesExistingPackTests(unittest.TestCase):
    def test_existing_qld_nsw_heights_are_not_rewritten(self) -> None:
        from build_pack import append_vic_rows

        existing = [
            {
                "id": "qld-keep",
                "lat": -27.5,
                "lng": 153.0,
                "clearanceHeightM": 4.3,
                "state": "QLD",
            },
            {
                "id": "NSW_TFNSW_29_0000001",
                "lat": -34.0011,
                "lng": 151.1145,
                "clearanceHeightM": 4.56,
                "state": "NSW",
            },
        ]
        vic = [
            {
                "id": "VIC_DTP_HC_1",
                "lat": -37.841982,
                "lng": 144.95955,
                "clearanceHeightM": 3.7,
                "state": "VIC",
            }
        ]
        merged = append_vic_rows(existing, vic)
        by_id = {row["id"]: row for row in merged}
        self.assertEqual(by_id["qld-keep"]["clearanceHeightM"], 4.3)
        self.assertEqual(by_id["NSW_TFNSW_29_0000001"]["clearanceHeightM"], 4.56)
        self.assertEqual(by_id["VIC_DTP_HC_1"]["clearanceHeightM"], 3.7)
        self.assertEqual(len(merged), 3)


if __name__ == "__main__":
    unittest.main()
