#!/usr/bin/env python3
"""Normalize TfNSW State Roads Vertical Clearances into the AU low-bridges schema.

Official source only. Never invent clearances, names, LGAs, or weights.
Physical roadside signs override this pack.
"""
from __future__ import annotations

from pathlib import Path

from export_from_truckie import LOW_MAX_M, title_road
from xlsx_reader import read_sheet_rows

NSW_PROVIDER = "nsw_tfnsw_vertical_clearances"
NSW_SOURCE_NAME = "Transport for NSW — NSW State Roads Vertical Clearances"
NSW_SOURCE_URL = (
    "https://opendata.transport.nsw.gov.au/dataset/nsw-state-roads-vertical-clearances"
)
NSW_DOWNLOAD_URL = (
    "https://opendata.transport.nsw.gov.au/data/dataset/"
    "de2efa35-95c2-484d-8259-63f56685e9ea/resource/"
    "65815d34-e4bd-456e-8707-349fcb422496/download/"
    "nsw-state-roads-vertical-clearances-october-2026.xlsx"
)
NSW_RETRIEVED_AT = "2026-12-24"
NSW_CLEARANCE_SHEET = "Oct 2026_Vertical Clearance"
NSW_ROAD_SHEET = "Road Desc"
SIGNAGE_NOTE = (
    "Physical roadside signs override this pack. "
    "Digital clearances can lag reality (e.g. after resurfacing)."
)


def published_clearance_m(raw: object) -> float | None:
    """Return the published height. Round Excel binary artifacts to 2 decimals."""
    if raw is None:
        return None
    text = str(raw).strip()
    if not text:
        return None
    try:
        height = float(text)
    except (TypeError, ValueError):
        return None
    if height <= 0:
        return None
    return round(height, 2)


def nsw_pack_id(bridge_number: str, road_number: str) -> str:
    bridge = str(bridge_number).strip()
    road = str(road_number).strip()
    return f"NSW_TFNSW_{bridge}_{road}"


def _coord(raw: object) -> float | None:
    if raw is None:
        return None
    text = str(raw).strip()
    if not text:
        return None
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


def _published_name(row: dict) -> str | None:
    for key in ("BRIDGE_NAME", "DESCRIPTION_TYPE"):
        value = (row.get(key) or "").strip()
        if value:
            return value
    return None


def road_lookup_from_rows(rows: list[dict]) -> dict[str, str]:
    out: dict[str, str] = {}
    for row in rows:
        number = str(row.get("RD_NO") or "").strip()
        descr = str(row.get("RD_DESCR") or "").strip()
        if not number or not descr:
            continue
        out[number.lstrip("0") or "0"] = descr
        out[number] = descr
    return out


def road_under_for(road_number: str | None, roads: dict[str, str]) -> str | None:
    if not road_number:
        return None
    raw = str(road_number).strip()
    descr = roads.get(raw) or roads.get(raw.lstrip("0") or "0")
    return title_road(descr)


def normalize_nsw_row(row: dict, roads: dict[str, str]) -> dict | None:
    height = published_clearance_m(row.get("MinOfCLEARANCE_HEIGHT"))
    if height is None or height > LOW_MAX_M:
        return None
    lat = _coord(row.get("LATITUDE"))
    lng = _coord(row.get("LONGITUDE"))
    if lat is None or lng is None:
        return None
    bridge_number = str(row.get("BRIDGE_NUMBER") or "").strip()
    road_number = str(row.get("RD_NO") or "").strip()
    if not bridge_number or not road_number:
        return None
    name = _published_name(row)
    if not name:
        return None
    over = (row.get("DESCRIPTION_OVER") or "").strip() or None
    return {
        "id": nsw_pack_id(bridge_number, road_number),
        "name": name,
        "lat": lat,
        "lng": lng,
        "state": "NSW",
        "lga": None,
        "roadUnder": road_under_for(road_number, roads),
        "roadOver": over,
        "clearanceHeightM": height,
        "passage": "under",
        "clearanceStatus": "verified",
        "clearanceSourceId": f"{bridge_number}/{road_number}",
        "clearanceProvider": NSW_PROVIDER,
        "weightRestriction": None,
        "signageNote": SIGNAGE_NOTE,
        "source": {
            "name": NSW_SOURCE_NAME,
            "url": NSW_SOURCE_URL,
            "retrievedAt": NSW_RETRIEVED_AT,
        },
    }


def load_nsw_low_rows(xlsx_path: Path) -> list[dict]:
    clearance_rows = read_sheet_rows(xlsx_path, NSW_CLEARANCE_SHEET)
    try:
        road_rows = read_sheet_rows(xlsx_path, NSW_ROAD_SHEET)
    except KeyError:
        road_rows = []
    # Road Desc sheet has a title row before RD_NO / RD_DESCR headers.
    if road_rows and "RD_NO" not in road_rows[0] and "RD_DESCR" not in road_rows[0]:
        # Reader already skipped to first non-empty header; handle title-only header.
        pass
    roads = road_lookup_from_rows(_road_desc_rows(xlsx_path))
    out: list[dict] = []
    for row in clearance_rows:
        normalized = normalize_nsw_row(row, roads)
        if normalized:
            out.append(normalized)
    return out


def _road_desc_rows(xlsx_path: Path) -> list[dict]:
    """Road Desc sheet uses a title row; locate the RD_NO header explicitly."""
    import zipfile
    import xml.etree.ElementTree as ET

    from xlsx_reader import (
        NS,
        _cell_value,
        _column_letter,
        _shared_strings,
        _sheet_path_for_name,
    )

    with zipfile.ZipFile(xlsx_path) as zf:
        shared = _shared_strings(zf)
        sheet = ET.fromstring(zf.read(_sheet_path_for_name(zf, NSW_ROAD_SHEET)))
        header: dict[str, str] | None = None
        out: list[dict] = []
        for row in sheet.findall("m:sheetData/m:row", NS):
            values: dict[str, str | None] = {}
            for cell in row.findall("m:c", NS):
                col = _column_letter(cell.attrib.get("r", ""))
                if col:
                    values[col] = _cell_value(cell, shared)
            labels = {(val or "").strip() for val in values.values()}
            if header is None:
                if "RD_NO" in labels and "RD_DESCR" in labels:
                    header = {
                        col: (val or "").strip()
                        for col, val in values.items()
                        if val
                    }
                continue
            mapped = {header[col]: values.get(col) for col in header}
            if any(v not in (None, "") for v in mapped.values()):
                out.append(mapped)
        return out
