"""
Catalog manager for Utah campgrounds with proximity and keyword filtering
"""
import json
import os
import math
from typing import List, Dict, Optional, Tuple
from .models import Campground

DATA_FILE = os.path.join(os.path.dirname(__file__), "data", "utah_campgrounds.json")

KNOWN_LOCATIONS = {
    "provo": (40.2338, -111.6585),
    "orem": (40.2969, -111.6946),
    "salt lake city": (40.7608, -111.8910),
    "slc": (40.7608, -111.8910),
    "salt lake": (40.7608, -111.8910),
    "sandy": (40.5700, -111.8590),
    "draper": (40.5247, -111.8638),
    "lehi": (40.3916, -111.8508),
    "american fork": (40.3769, -111.7958),
    "spanish fork": (40.1150, -111.6549),
    "payson": (40.0444, -111.7322),
    "heber": (40.5070, -111.4132),
    "midway": (40.5125, -111.4746),
    "park city": (40.6461, -111.4980),
    "kamas": (40.6427, -111.2807),
    "ogden": (41.2230, -111.9738),
    "logan": (41.7370, -111.8338),
    "bear lake": (41.9566, -111.3965),
    "garden city": (41.9463, -111.3958),
    "moab": (38.5733, -109.5498),
    "st george": (37.0965, -113.5684),
    "st. george": (37.0965, -113.5684),
    "springdale": (37.1889, -112.9986),
    "cedar city": (37.6775, -113.0618),
    "vernal": (40.4555, -109.5287),
    "price": (39.5994, -110.8107),
    "richfield": (38.7725, -112.0841),
    "torrey": (38.2994, -111.4196),
    "boulder": (37.9069, -111.4216),
    "escalante": (37.7703, -111.6021),
    "kanab": (37.0475, -112.5263),
    "blanding": (37.6242, -109.4782),
    "monticello": (37.8714, -109.3435),
    "flaming gorge": (40.9419, -109.5785),
    "manila": (40.9880, -109.7232)
}

def haversine_miles(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    if lat1 is None or lon1 is None or lat2 is None or lon2 is None:
        return 9999.0
    R = 3958.8 # Radius of Earth in miles
    dLat = math.radians(lat2 - lat1)
    dLon = math.radians(lon2 - lon1)
    a = (math.sin(dLat / 2) ** 2 + 
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dLon / 2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

def load_catalog() -> List[Campground]:
    if not os.path.exists(DATA_FILE):
        return []
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        raw_list = json.load(f)
    
    return [
        Campground(
            facility_id=str(item["facility_id"]),
            name=item["name"],
            parent_name=item.get("parent_name"),
            org_name=item.get("org_name"),
            region=item.get("region", "Other Utah"),
            city=item.get("city"),
            state=item.get("state", "UT"),
            latitude=item.get("latitude"),
            longitude=item.get("longitude"),
            reservable=item.get("reservable", True),
            booking_url=item.get("booking_url", f"https://www.recreation.gov/camping/campgrounds/{item['facility_id']}"),
            preview_image=item.get("preview_image")
        )
        for item in raw_list
    ]

def get_regions(catalog: List[Campground]) -> Dict[str, int]:
    counts = {}
    for c in catalog:
        counts[c.region] = counts.get(c.region, 0) + 1
    return dict(sorted(counts.items(), key=lambda x: (-x[1], x[0])))

def resolve_location(loc_str: str) -> Optional[Tuple[float, float, str]]:
    clean = loc_str.lower().strip()
    if clean in KNOWN_LOCATIONS:
        lat, lng = KNOWN_LOCATIONS[clean]
        return lat, lng, clean.title()
    # Check comma separated coords e.g. "40.23,-111.65"
    if "," in clean:
        parts = clean.split(",")
        try:
            return float(parts[0]), float(parts[1]), f"Coordinates ({parts[0]}, {parts[1]})"
        except ValueError:
            pass
    return None

def filter_campgrounds(
    catalog: List[Campground],
    query: Optional[str] = None,
    region: Optional[str] = None,
    near: Optional[str] = None,
    max_radius_miles: float = 45.0,
    agency: Optional[str] = None,
    reservable_only: bool = True
) -> Tuple[List[Campground], Optional[str]]:
    results = []
    
    q_lower = query.lower().strip() if query else None
    r_lower = region.lower().strip() if region else None
    a_lower = agency.lower().strip() if agency else None

    # Handle --near location
    ref_coords = None
    location_label = None
    if near:
        resolved = resolve_location(near)
        if resolved:
            ref_lat, ref_lng, location_label = resolved
            ref_coords = (ref_lat, ref_lng)

    region_aliases = {
        "uintas": "High Uintas",
        "uinta": "High Uintas",
        "mirror-lake": "High Uintas",
        "wasatch": "Wasatch Front & Back",
        "cottonwood": "Wasatch Front & Back",
        "salt-lake": "Wasatch Front & Back",
        "slc": "Wasatch Front & Back",
        "moab": "Moab / Arches / Canyonlands",
        "arches": "Moab / Arches / Canyonlands",
        "canyonlands": "Moab / Arches / Canyonlands",
        "zion": "Zion / St. George",
        "st-george": "Zion / St. George",
        "bryce": "Bryce / Escalante",
        "escalante": "Bryce / Escalante",
        "capitol-reef": "Capitol Reef",
        "flaming-gorge": "Flaming Gorge / Ashley NF",
        "ashley": "Flaming Gorge / Ashley NF",
        "bear-lake": "Bear Lake / Logan",
        "logan": "Bear Lake / Logan",
        "manti": "Manti-La Sal",
        "la-sal": "Manti-La Sal",
        "fishlake": "Fishlake NF / Central UT",
        "dixie": "Dixie NF / SW Utah",
        "san-juan": "San Juan / Bears Ears",
        "bears-ears": "San Juan / Bears Ears",
        "san-rafael": "San Rafael Swell",
        "swell": "San Rafael Swell",
        "dinosaur": "Dinosaur / Vernal",
        "lake-powell": "Lake Powell / Glen Canyon",
        "glen-canyon": "Lake Powell / Glen Canyon"
    }

    if r_lower in region_aliases:
        r_target = region_aliases[r_lower].lower()
    else:
        r_target = r_lower

    for c in catalog:
        if reservable_only and not c.reservable:
            continue

        # Proximity filter
        if ref_coords:
            dist = haversine_miles(ref_coords[0], ref_coords[1], c.latitude, c.longitude)
            if dist > max_radius_miles:
                continue
            # Attach distance attribute dynamically
            c.distance_miles = dist
        else:
            c.distance_miles = None
            
        if r_target:
            if r_target not in c.region.lower() and r_target not in (c.parent_name or "").lower():
                continue
                
        if a_lower:
            org_str = (c.org_name or "").lower()
            if a_lower not in org_str:
                continue

        if q_lower:
            searchable = f"{c.name} {c.parent_name or ''} {c.region} {c.city or ''} {c.facility_id}".lower()
            if q_lower not in searchable:
                continue

        results.append(c)

    if ref_coords:
        results.sort(key=lambda x: getattr(x, "distance_miles", 999))

    return results, location_label
