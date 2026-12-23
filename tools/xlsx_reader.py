#!/usr/bin/env python3
"""Minimal stdlib reader for official TfNSW XLSX workbooks (no third-party deps)."""
from __future__ import annotations

import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
REL_NS = {"r": "http://schemas.openxmlformats.org/package/2006/relationships"}
WB_REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"


def _shared_strings(zf: zipfile.ZipFile) -> list[str]:
    if "xl/sharedStrings.xml" not in zf.namelist():
        return []
    root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
    out: list[str] = []
    for si in root.findall("m:si", NS):
        texts = [t.text or "" for t in si.findall(".//m:t", NS)]
        out.append("".join(texts))
    return out


def _cell_value(cell: ET.Element, shared: list[str]) -> str | None:
    cell_type = cell.attrib.get("t")
    value = cell.find("m:v", NS)
    if value is None:
        inline = cell.find("m:is", NS)
        if inline is None:
            return None
        return "".join((t.text or "") for t in inline.findall(".//m:t", NS))
    raw = value.text
    if raw is None:
        return None
    if cell_type == "s":
        return shared[int(raw)]
    return raw


def _column_letter(ref: str) -> str:
    return "".join(ch for ch in ref if ch.isalpha())


def _sheet_path_for_name(zf: zipfile.ZipFile, sheet_name: str) -> str:
    workbook = ET.fromstring(zf.read("xl/workbook.xml"))
    rels = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
    rid_to_target = {
        rel.attrib["Id"]: rel.attrib["Target"]
        for rel in rels.findall("r:Relationship", REL_NS)
    }
    for sheet in workbook.findall("m:sheets/m:sheet", NS):
        if sheet.attrib.get("name") != sheet_name:
            continue
        target = rid_to_target[sheet.attrib[WB_REL]]
        if target.startswith("/"):
            return target.lstrip("/")
        if target.startswith("xl/"):
            return target
        return f"xl/{target}"
    raise KeyError(f"sheet not found: {sheet_name}")


def read_sheet_rows(path: Path, sheet_name: str) -> list[dict[str, str | None]]:
    """Return data rows keyed by the first header row's cell values."""
    with zipfile.ZipFile(path) as zf:
        shared = _shared_strings(zf)
        sheet = ET.fromstring(zf.read(_sheet_path_for_name(zf, sheet_name)))
        rows = sheet.findall("m:sheetData/m:row", NS)
        header: dict[str, str] | None = None
        out: list[dict[str, str | None]] = []
        for row in rows:
            values: dict[str, str | None] = {}
            for cell in row.findall("m:c", NS):
                col = _column_letter(cell.attrib.get("r", ""))
                if col:
                    values[col] = _cell_value(cell, shared)
            if header is None:
                labels = {col: (val or "").strip() for col, val in values.items() if val}
                if labels:
                    header = labels
                continue
            mapped = {
                header[col]: values.get(col)
                for col in header
            }
            if any(v not in (None, "") for v in mapped.values()):
                out.append(mapped)
        return out
