#!/usr/bin/env python3
"""Normalize VicRoads / DTP Height Clearances into the AU low-bridges schema.

Official FeatureServer records only. HV_MIN is used as published.
Never invent clearances, names, LGAs, or weights.
Physical roadside signs override this pack.
"""
from __future__ import annotations

import json
from pathlib import Path

from export_from_truckie import LOW_MAX_M

VIC_PROVIDER = "vic_dtp_height_clearances"
VIC_SOURCE_NAME = "VicRoads / DTP — Height Clearances"
VIC_SOURCE_URL = (
    "https://services2.arcgis.com/18ajPSI0b3ppsmMt/ArcGIS/rest/services/"
    "Height_Clearances/FeatureServer/0"
)
VIC_RETRIEVED_AT = "2026-12-24"
SIGNAGE_NOTE = (
    "Physical roadside signs override this pack. "
    "Digital clearances can lag reality (e.g. after resurfacing)."
)


def published_clearance_m(raw: object) -> float | int | None:
    """Return the published HV_MIN. Do not substitute directional values."""
    if raw is None:
        return None
    if isinstance(raw, bool):
        return None
    if isinstance(raw, int):
        return raw if raw > 0 else None
    if isinstance(raw, float):
        return raw if raw > 0 else None
    text = str(raw).strip()
    if not text:
        return None
    try:
        height = float(text)
    except (TypeError, ValueError):
        return None
    if height <= 0:
        return None
    if height.is_integer() and "." not in text:
        return int(height)
    return height


def vic_pack_id(object_id: object) -> str:
    return f"VIC_DTP_HC_{int(object_id)}"


def _published_text(raw: object) -> str | None:
    if raw is None:
        return None
    text = str(raw).strip()
    return text or None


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


def _usable_pair(lat: float | None, lng: float | None) -> bool:
    if lat is None or lng is None:
        return False
    if lat == 0.0 and lng == 0.0:
        return False
    return -90.0 <= lat <= 90.0 and -180.0 <= lng <= 180.0


def feature_coords(feature: dict) -> tuple[float, float] | tuple[None, None]:
    """Prefer published LATITUDE/LONGITUDE; otherwise official FeatureServer geometry."""
    attrs = feature.get("attributes") or {}
    lat = _coord(attrs.get("LATITUDE"))
    lng = _coord(attrs.get("LONGITUDE"))
    if _usable_pair(lat, lng):
        return lat, lng  # type: ignore[return-value]
    geometry = feature.get("geometry") or {}
    geom_lat = _coord(geometry.get("y"))
    geom_lng = _coord(geometry.get("x"))
    if _usable_pair(geom_lat, geom_lng):
        return geom_lat, geom_lng  # type: ignore[return-value]
    return None, None


def normalize_vic_feature(feature: dict) -> dict | None:
    attrs = feature.get("attributes") or {}
    height = published_clearance_m(attrs.get("HV_MIN"))
    if height is None or float(height) > LOW_MAX_M:
        return None
    lat, lng = feature_coords(feature)
    if lat is None or lng is None:
        return None
    object_id = attrs.get("OBJECTID")
    if object_id is None:
        return None
    return {
        "id": vic_pack_id(object_id),
        "name": None,
        "lat": lat,
        "lng": lng,
        "state": "VIC",
        "lga": None,
        "roadUnder": _published_text(attrs.get("ROAD_NAME")),
        "roadOver": _published_text(attrs.get("STRUCTURE_TYPE")),
        "clearanceHeightM": height,
        "passage": "under",
        "clearanceStatus": "verified",
        "clearanceSourceId": str(int(object_id)),
        "clearanceProvider": VIC_PROVIDER,
        "weightRestriction": None,
        "signageNote": SIGNAGE_NOTE,
        "source": {
            "name": VIC_SOURCE_NAME,
            "url": VIC_SOURCE_URL,
            "retrievedAt": VIC_RETRIEVED_AT,
        },
    }


def load_vic_low_rows(path: Path) -> list[dict]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    features = payload.get("features") if isinstance(payload, dict) else payload
    if not isinstance(features, list):
        raise ValueError("Victorian Height Clearances JSON must be a FeatureServer query or feature list")
    out: list[dict] = []
    for feature in features:
        if not isinstance(feature, dict):
            continue
        if "attributes" not in feature and "HV_MIN" in feature:
            feature = {"attributes": feature, "geometry": feature.get("geometry")}
        normalized = normalize_vic_feature(feature)
        if normalized:
            out.append(normalized)
    return out
