"""Official upstream attribution records for the AU low-bridges pack."""
from __future__ import annotations

CHANGES = "Changes were made to the source dataset."

ATTRIBUTIONS: list[dict[str, object]] = [
    {
        "id": "tmr-structure-clearances",
        "name": "Structure clearances - Queensland",
        "copyright": "© State of Queensland (Transport and Main Roads), 2025",
        "license": "Creative Commons Attribution 3.0",
        "licenseUrl": "https://creativecommons.org/licenses/by/3.0/au/",
        "url": "https://www.data.qld.gov.au/dataset/structure-clearances-queensland",
        "modified": True,
        "changes": CHANGES,
    },
    {
        "id": "bcc-road-height-restrictions",
        "name": "Road height restrictions — Brisbane City Council",
        "copyright": "© Brisbane City Council 2021",
        "license": "CC BY 4.0",
        "licenseUrl": "https://creativecommons.org/licenses/by/4.0/",
        "url": "https://data.brisbane.qld.gov.au/explore/dataset/road-restrictions/",
        "disclaimer": (
            "The low clearance height restrictions information given is correct and current "
            "to the best of our knowledge, but we do not guarantee accuracy. "
            "Brisbane City Council does not guarantee that the information posted is always "
            "current or correct."
        ),
        "modified": True,
        "changes": CHANGES,
    },
    {
        "id": "queensland-rail-seq-bridges",
        "name": "Low rail bridges in South East Queensland",
        "copyright": (
            "Copyright of all materials presented on Queensland Rail websites including "
            "source codes, content and artwork, except for material produced by others "
            "and reproduced with permission, is vested in Queensland Rail."
        ),
        "license": "Copyright vested in Queensland Rail",
        "licenseUrl": "https://www.queenslandrail.com.au/aboutus/legal/copyright",
        "url": "https://www.queenslandrail.com.au/forcustomers/safetysecurity/railbridges",
        "modified": True,
        "changes": CHANGES,
    },
    {
        "id": "tfnsw-state-roads-vertical-clearances",
        "name": "NSW State Roads Vertical Clearances",
        "copyright": "© State of New South Wales (Transport for NSW)",
        "license": "Creative Commons Attribution 4.0",
        "licenseUrl": "https://creativecommons.org/licenses/by/4.0/",
        "url": "https://opendata.transport.nsw.gov.au/dataset/nsw-state-roads-vertical-clearances",
        "disclaimer": (
            "The NSW State Roads Vertical Clearances dataset available on or from this website "
            "is intended as a general reference source and provided for information purposes only. "
            "Information, data and advice on this website is provided on the basis that site users "
            "are responsible for assessing the relevance and accuracy of its content. We make no "
            "representations, express or implied, as to the accuracy, currency or usefulness of the "
            "content of, or data available, on this site. Transport for NSW and the NSW Government "
            "accept no liability to any person for the information, data or advice (or the use of "
            "such information, data or advice) which is provided on this website or incorporated "
            "into it by reference."
        ),
        "modified": True,
        "changes": CHANGES,
    },
    {
        "id": "vicroads-height-clearances",
        "name": "Height Clearances",
        "copyright": "Acknowledge VicRoads as the copyright owner.",
        "license": "VicRoads copyright",
        "url": (
            "https://services2.arcgis.com/18ajPSI0b3ppsmMt/ArcGIS/rest/services/"
            "Height_Clearances/FeatureServer/0"
        ),
        "modified": True,
        "changes": "Records were reformatted into the pack schema. Clearance values were used as provided.",
    },
]
