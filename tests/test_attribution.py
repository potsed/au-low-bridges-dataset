#!/usr/bin/env python3
"""TDD: dataset attribution must follow each upstream licence exactly."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

GNAF_UNUSED = None  # address packs are a separate Truckie surface

TMR_COPYRIGHT = "© State of Queensland (Transport and Main Roads), 2025"
BCC_COPYRIGHT = "© Brisbane City Council 2021"
QR_COPYRIGHT = (
    "Copyright of all materials presented on Queensland Rail websites including "
    "source codes, content and artwork, except for material produced by others "
    "and reproduced with permission, is vested in Queensland Rail."
)
TFNSW_COPYRIGHT = "© State of New South Wales (Transport for NSW)"
VICROADS_COPYRIGHT = "Acknowledge VicRoads as the copyright owner."
CHANGES = "Changes were made to the source dataset."


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


class AttributionTests(unittest.TestCase):
    def test_license_data_includes_official_upstream_attribution(self) -> None:
        text = _read(ROOT / "LICENSE-DATA")
        self.assertIn(TMR_COPYRIGHT, text)
        self.assertIn("Creative Commons Attribution 3.0", text)
        self.assertIn("but we do not guarantee accuracy", text)
        self.assertIn("does not guarantee that the information posted is always current or correct", text)
        self.assertIn(
            "Transport for NSW and the NSW Government accept no liability",
            text,
        )
        self.assertIn("https://creativecommons.org/licenses/by/3.0/au/", text)
        self.assertIn(BCC_COPYRIGHT, text)
        self.assertIn("CC BY 4.0", text)
        self.assertIn(QR_COPYRIGHT, text)
        self.assertIn(TFNSW_COPYRIGHT, text)
        self.assertIn(VICROADS_COPYRIGHT, text)
        self.assertIn("Creative Commons Attribution 4.0", text)
        self.assertIn("https://creativecommons.org/licenses/by/4.0/", text)
        self.assertIn(CHANGES, text)
        self.assertNotIn("Unverified", text)

    def test_readme_cites_official_attribution_not_only_urls(self) -> None:
        text = _read(ROOT / "README.md")
        self.assertIn(TMR_COPYRIGHT, text)
        self.assertIn(BCC_COPYRIGHT, text)
        self.assertIn(QR_COPYRIGHT, text)
        self.assertIn(TFNSW_COPYRIGHT, text)
        self.assertIn(VICROADS_COPYRIGHT, text)
        self.assertIn(CHANGES, text)

    def test_manifest_carries_required_attribution_records(self) -> None:
        path = DATA / "manifest.json"
        if not path.is_file():
            self.skipTest("data/manifest.json missing")
        manifest = json.loads(path.read_text(encoding="utf-8"))
        attributions = manifest["attributions"]
        by_id = {row["id"]: row for row in attributions}
        self.assertEqual(by_id["tmr-structure-clearances"]["copyright"], TMR_COPYRIGHT)
        self.assertEqual(
            by_id["tmr-structure-clearances"]["license"],
            "Creative Commons Attribution 3.0",
        )
        self.assertIn("but we do not guarantee accuracy", by_id["bcc-road-height-restrictions"]["disclaimer"])
        self.assertIn(
            "accept no liability",
            by_id["tfnsw-state-roads-vertical-clearances"]["disclaimer"],
        )
        self.assertEqual(by_id["bcc-road-height-restrictions"]["copyright"], BCC_COPYRIGHT)
        self.assertEqual(by_id["queensland-rail-seq-bridges"]["copyright"], QR_COPYRIGHT)
        self.assertEqual(
            by_id["tfnsw-state-roads-vertical-clearances"]["copyright"],
            TFNSW_COPYRIGHT,
        )
        self.assertEqual(
            by_id["vicroads-height-clearances"]["copyright"],
            VICROADS_COPYRIGHT,
        )
        for row in attributions:
            self.assertTrue(row["name"])
            self.assertTrue(row["license"])
            self.assertTrue(row["url"].startswith("http"))
            self.assertTrue(row["modified"])
            self.assertTrue(row["changes"])
            if row["id"] != "vicroads-height-clearances":
                self.assertEqual(row["changes"], CHANGES)
        self.assertEqual(
            by_id["vicroads-height-clearances"]["changes"],
            "Records were reformatted into the pack schema. Clearance values were used as provided.",
        )


if __name__ == "__main__":
    unittest.main()
