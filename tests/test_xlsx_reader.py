#!/usr/bin/env python3
"""TDD: stdlib XLSX reader for the official TfNSW workbook shape."""
from __future__ import annotations

import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from xlsx_reader import read_sheet_rows  # noqa: E402

MINI_XLSX_CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
  <Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
  <Override PartName="/xl/sharedStrings.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sharedStrings+xml"/>
</Types>
"""

MINI_WORKBOOK = """<?xml version="1.0" encoding="UTF-8"?>
<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"
          xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <sheets>
    <sheet name="Oct 2026_Vertical Clearance" sheetId="1" r:id="rId1"/>
  </sheets>
</workbook>
"""

MINI_WORKBOOK_RELS = """<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>
</Relationships>
"""

MINI_SHARED = """<?xml version="1.0" encoding="UTF-8"?>
<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" count="3" uniqueCount="3">
  <si><t>BRIDGE_NUMBER</t></si>
  <si><t>MinOfCLEARANCE_HEIGHT</t></si>
  <si><t>29</t></si>
</sst>
"""

MINI_SHEET = """<?xml version="1.0" encoding="UTF-8"?>
<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <sheetData>
    <row r="1">
      <c r="A1" t="s"><v>0</v></c>
      <c r="B1" t="s"><v>1</v></c>
    </row>
    <row r="2">
      <c r="A2" t="s"><v>2</v></c>
      <c r="B2"><v>4.56</v></c>
    </row>
  </sheetData>
</worksheet>
"""


def write_mini_xlsx(path: Path) -> None:
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("[Content_Types].xml", MINI_XLSX_CONTENT_TYPES)
        zf.writestr("xl/workbook.xml", MINI_WORKBOOK)
        zf.writestr("xl/_rels/workbook.xml.rels", MINI_WORKBOOK_RELS)
        zf.writestr("xl/sharedStrings.xml", MINI_SHARED)
        zf.writestr("xl/worksheets/sheet1.xml", MINI_SHEET)


class XlsxReaderTests(unittest.TestCase):
    def test_reads_named_sheet_as_header_maps(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "mini.xlsx"
            write_mini_xlsx(path)
            rows = read_sheet_rows(path, "Oct 2026_Vertical Clearance")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["BRIDGE_NUMBER"], "29")
        self.assertEqual(rows[0]["MinOfCLEARANCE_HEIGHT"], "4.56")


if __name__ == "__main__":
    unittest.main()
