#!/usr/bin/env python3
"""TDD: validate AU low-bridges pack schema + low-only / required-field rules."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
TOOLS = ROOT / "tools"

sys.path.insert(0, str(TOOLS))
from export_from_truckie import (  # noqa: E402
    LOW_MAX_M,
    is_low_row,
    normalize_row,
    tmr_road_pair,
)


def load_pack() -> dict:
    path = DATA / "pack.json"
    if not path.is_file():
        raise unittest.SkipTest("data/pack.json missing — run tools/export_from_truckie.py")
    return json.loads(path.read_text())


def load_bridges_wire() -> list:
    path = DATA / "bridges.json"
    if not path.is_file():
        raise unittest.SkipTest("data/bridges.json missing")
    return json.loads(path.read_text())


class PackSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.pack_doc = load_pack()
        cls.truckie_rows = load_bridges_wire()

    def test_manifest_semver_and_low_only(self) -> None:
        m = self.pack_doc["manifest"]
        self.assertEqual(m["region"], "AU")
        self.assertRegex(m["version"], r"^[0-9]+\.[0-9]+\.[0-9]+$")
        self.assertTrue(m["lowOnly"])
        self.assertEqual(m["lowClearanceMaxM"], LOW_MAX_M)
        self.assertIn("gaps", m["coverage"])
        self.assertTrue(any("NHVR" in g for g in m["coverage"]["gaps"]))
        self.assertTrue(any("NSW" in item for item in m["coverage"]["included"]))
        self.assertTrue(any("VIC" in item for item in m["coverage"]["included"]))

    def test_every_bridge_has_required_fields(self) -> None:
        for b in self.pack_doc["bridges"]:
            self.assertTrue(b["id"])
            self.assertIsInstance(b["lat"], (int, float))
            self.assertIsInstance(b["lng"], (int, float))
            self.assertIsInstance(b["clearanceHeightM"], (int, float))
            self.assertGreater(b["clearanceHeightM"], 0)
            src = b["source"]
            self.assertTrue(src["name"])
            self.assertTrue(src["url"].startswith("http"))
            self.assertRegex(src["retrievedAt"], r"^\d{4}-\d{2}-\d{2}$")

    def test_low_only_semantics(self) -> None:
        for b in self.pack_doc["bridges"]:
            h = float(b["clearanceHeightM"])
            if b.get("clearanceProvider") == "queensland_rail":
                self.assertLess(h, 5.4)
            else:
                self.assertLessEqual(h, LOW_MAX_M)

    def test_no_duplicate_ids(self) -> None:
        ids = [b["id"] for b in self.pack_doc["bridges"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertGreaterEqual(len(ids), 50)

    def test_prefer_null_over_inventing_lga_weight(self) -> None:
        for b in self.pack_doc["bridges"]:
            self.assertIsNone(b["lga"])
            self.assertIsNone(b["weightRestriction"])

    def test_road_under_documented_when_missing(self) -> None:
        for b in self.pack_doc["bridges"]:
            self.assertIn("roadUnder", b)
            self.assertIn("roadOver", b)
            if b["roadUnder"] is not None:
                self.assertTrue(str(b["roadUnder"]).strip())

    def test_passage_enum(self) -> None:
        allowed = {"under", "over", "both", "unknown"}
        for b in self.pack_doc["bridges"]:
            self.assertIn(b["passage"], allowed)

    def test_state_qld_nsw_or_vic(self) -> None:
        states = {b["state"] for b in self.pack_doc["bridges"]}
        self.assertTrue(states <= {"QLD", "NSW", "VIC"})
        self.assertIn("QLD", states)
        self.assertIn("NSW", states)
        self.assertIn("VIC", states)

    def test_nsw_rows_cite_tfnsw(self) -> None:
        nsw = [b for b in self.pack_doc["bridges"] if b["state"] == "NSW"]
        self.assertGreaterEqual(len(nsw), 1)
        for b in nsw:
            self.assertTrue(b["id"].startswith("NSW_TFNSW_"))
            self.assertEqual(b["clearanceProvider"], "nsw_tfnsw_vertical_clearances")
            self.assertIn("Transport for NSW", b["source"]["name"])
            self.assertLessEqual(float(b["clearanceHeightM"]), 4.6)

    def test_vic_rows_cite_vicroads_and_keep_published_height(self) -> None:
        vic = [b for b in self.pack_doc["bridges"] if b["state"] == "VIC"]
        self.assertGreaterEqual(len(vic), 1)
        for b in vic:
            self.assertTrue(b["id"].startswith("VIC_DTP_HC_"))
            self.assertEqual(b["clearanceProvider"], "vic_dtp_height_clearances")
            self.assertIn("VicRoads", b["source"]["name"])
            self.assertIn("DTP", b["source"]["name"])
            self.assertLessEqual(float(b["clearanceHeightM"]), 4.6)

    def test_existing_qld_nsw_row_count_unchanged_from_v020(self) -> None:
        qld = [b for b in self.pack_doc["bridges"] if b["state"] == "QLD"]
        nsw = [b for b in self.pack_doc["bridges"] if b["state"] == "NSW"]
        self.assertEqual(len(qld), 160)
        self.assertEqual(len(nsw), 153)

    def test_truckie_wire_array_mirrors_source_object(self) -> None:
        self.assertEqual(len(self.truckie_rows), len(self.pack_doc["bridges"]))
        for row in self.truckie_rows:
            self.assertIn("source", row)
            self.assertEqual(row["clearanceRetrievedAt"], row["source"]["retrievedAt"])
            self.assertIn(row["source"]["name"], row["clearanceSource"])
            self.assertIsInstance(row["clearanceHeightM"], (int, float))

    def test_geojson_feature_count_matches(self) -> None:
        path = DATA / "bridges.geojson"
        if not path.is_file():
            self.skipTest("geojson missing")
        geo = json.loads(path.read_text())
        self.assertEqual(len(geo["features"]), len(self.pack_doc["bridges"]))
        f0 = geo["features"][0]
        self.assertEqual(f0["geometry"]["type"], "Point")
        self.assertEqual(len(f0["geometry"]["coordinates"]), 2)

    def test_tmr_road_pair_underpass_prefers_on_roads(self) -> None:
        under, over = tmr_road_pair(
            "Paradise Road Underpass (Southbound)",
            "PACIFIC HIGHWAY (PACIFIC MOTORWAY)",
            "SPRINGWOOD CONNECTION ROAD",
        )
        self.assertEqual(under, "Pacific Highway (Pacific Motorway)")
        self.assertEqual(over, "Springwood Connection Road")

    def test_tmr_road_pair_overpass_prefers_over_roads_as_under(self) -> None:
        under, over = tmr_road_pair(
            "Swanbank Road Overpass",
            "SWANBANK ROAD",
            "CUNNINGHAM HIGHWAY (IPSWICH - WARWICK)",
        )
        self.assertEqual(under, "Cunningham Highway (Ipswich - Warwick)")
        self.assertEqual(over, "Swanbank Road")

    def test_rejects_row_without_height(self) -> None:
        row = {
            "id": "x",
            "name": "No height",
            "lat": -27.0,
            "lng": 153.0,
            "clearanceStatus": "unknown",
            "clearanceProvider": "tmr_structure_clearances",
            "clearanceRetrievedAt": "2026-11-23",
        }
        self.assertFalse(is_low_row(row))
        self.assertIsNone(normalize_row(row, {}, {}))

    def test_json_only_artifacts(self) -> None:
        self.assertTrue((DATA / "bridges.json").is_file())
        self.assertTrue((DATA / "pack.json").is_file())
        # Explicitly no TOON (dropped).
        self.assertFalse((DATA / "bridges.toon").exists())
        self.assertFalse((DATA / "pack.toon").exists())


if __name__ == "__main__":
    unittest.main()
