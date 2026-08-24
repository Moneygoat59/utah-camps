"""
Crawler to fetch and compile a comprehensive catalog of all Utah campgrounds from Recreation.gov
"""
import json
import os
import requests
from typing import List, Dict, Any

HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64; rv:120.0) Gecko/20100101 Firefox/120.0",
    "Accept": "application/json, text/plain, */*"
}

UTAH_BBOX = {
    "min_lat": 36.99,
    "max_lat": 42.01,
    "min_lng": -114.05,
    "max_lng": -109.04
}

def determine_region(name: str, parent_name: str = None, org_name: str = None, city: str = None) -> str:
    text = f"{name} {parent_name or ''} {org_name or ''} {city or ''}".lower()
    
    if any(k in text for k in ["zion", "springdale", "virgin", "la verkin", "kolob"]):
        return "Zion / St. George"
    if any(k in text for k in ["arches", "moab", "canyonlands", "dead horse", "castle valley", "potash", "sand flats", "ken's lake"]):
        return "Moab / Arches / Canyonlands"
    if any(k in text for k in ["bryce", "escalante", "boulder", "kodachrome", "calf creek", "grand staircase"]):
        return "Bryce / Escalante"
    if any(k in text for k in ["capitol reef", "torrey", "fruita"]):
        return "Capitol Reef"
    if any(k in text for k in ["flaming gorge", "manila", "dutch john"]):
        return "Flaming Gorge / Ashley NF"
    if any(k in text for k in ["bear lake", "logan canyon", "garden city", "tony grove", "beaver creek"]):
        return "Bear Lake / Logan"
    if any(k in text for k in ["mirror lake", "provo river", "uinta", "kamas", "duchesne", "moon lake", "currant creek"]):
        return "High Uintas"
    if any(k in text for k in ["cottonwood", "millcreek", "wasatch", "american fork", "tibble", "timpanogos", "alpine loop", "spruces", "granite flat", "jordanelle", "heber", "midway", "salt lake"]):
        return "Wasatch Front & Back"
    if any(k in text for k in ["manti", "la sal", "skyline drive", "sanpete", "ferron", "huntington", "joes valley", "epraim"]):
        return "Manti-La Sal"
    if any(k in text for k in ["fishlake", "fish lake", "richfield", "beaver", "pando", "salina"]):
        return "Fishlake NF / Central UT"
    if any(k in text for k in ["dixie", "cedar breaks", "cedar city", "pine valley", "duck creek", "panguitch", "navajo lake"]):
        return "Dixie NF / SW Utah"
    if any(k in text for k in ["bears ears", "blanding", "monticello", "monument valley", "san juan", "comb wash"]):
        return "San Juan / Bears Ears"
    if any(k in text for k in ["san rafael", "swell", "green river", "goblin valley", "price", "wedge"]):
        return "San Rafael Swell"
    if any(k in text for k in ["dinosaur", "vernal", "split mountain"]):
        return "Dinosaur / Vernal"
    if any(k in text for k in ["glen canyon", "lake powell", "bullfrog", "halls crossing", "wahweap"]):
        return "Lake Powell / Glen Canyon"

    if "uinta" in (parent_name or "").lower():
        return "High Uintas"
    if "ashley" in (parent_name or "").lower():
        return "Flaming Gorge / Ashley NF"
    if "dixie" in (parent_name or "").lower():
        return "Dixie NF / SW Utah"
    if "fishlake" in (parent_name or "").lower():
        return "Fishlake NF / Central UT"
    if "manti" in (parent_name or "").lower():
        return "Manti-La Sal"

    return "Other Utah"

def fetch_all_utah_campgrounds() -> List[Dict[str, Any]]:
    print("🔍 Querying Recreation.gov for all Utah campgrounds...")
    campgrounds_map = {}
    
    start = 0
    size = 100
    while True:
        params = {
            "q": "Utah",
            "entity_type": "campground",
            "size": size,
            "start": start
        }
        resp = requests.get("https://www.recreation.gov/api/search", headers=HEADERS, params=params, timeout=15)
        if resp.status_code != 200:
            print(f"Error fetching search results: {resp.status_code}")
            break
            
        data = resp.json()
        results = data.get("results", [])
        if not results:
            break
            
        for item in results:
            if item.get("entity_type") != "campground":
                continue
                
            fid = item.get("entity_id")
            if not fid:
                continue
                
            state = item.get("state_code", "")
            city = item.get("city", "")
            lat = item.get("latitude")
            lng = item.get("longitude")
            
            # Verify it belongs in Utah
            is_utah = (state in ["Utah", "UT"] or "UT" in city)
            if not is_utah and lat and lng:
                try:
                    f_lat = float(lat)
                    f_lng = float(lng)
                    if (UTAH_BBOX["min_lat"] <= f_lat <= UTAH_BBOX["max_lat"] and 
                        UTAH_BBOX["min_lng"] <= f_lng <= UTAH_BBOX["max_lng"]):
                        is_utah = True
                except ValueError:
                    pass
                    
            if not is_utah:
                continue
                
            name = item.get("name", "").strip()
            parent = item.get("parent_name", "").strip() or None
            org = item.get("org_name", "").strip() or None
            region = determine_region(name, parent, org, city)
            
            campgrounds_map[fid] = {
                "facility_id": str(fid),
                "name": name,
                "parent_name": parent,
                "org_name": org,
                "region": region,
                "city": city or None,
                "state": "UT",
                "latitude": float(lat) if lat else None,
                "longitude": float(lng) if lng else None,
                "reservable": bool(item.get("reservable", True)),
                "booking_url": f"https://www.recreation.gov/camping/campgrounds/{fid}",
                "preview_image": item.get("preview_image_url")
            }
            
        start += size
        if start >= data.get("total", 0):
            break

    print(f"✅ Found {len(campgrounds_map)} Utah campgrounds!")
    return list(campgrounds_map.values())

def refresh_catalog_file() -> int:
    camps = fetch_all_utah_campgrounds()
    out_dir = os.path.join(os.path.dirname(__file__), "data")
    os.makedirs(out_dir, exist_ok=True)
    out_file = os.path.join(out_dir, "utah_campgrounds.json")
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(camps, f, indent=2)
    print(f"💾 Saved {len(camps)} campgrounds to {out_file}")
    return len(camps)

if __name__ == "__main__":
    refresh_catalog_file()
