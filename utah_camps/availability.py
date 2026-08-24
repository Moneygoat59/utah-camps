"""
Recreation.gov availability scanner and analyzer with rate limit backoff
"""
import time
import random
import requests
import concurrent.futures
from typing import List, Dict, Set, Optional, Callable
from .models import Campground, Campsite, CampgroundAvailability

HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64; rv:120.0) Gecko/20100101 Firefox/120.0",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
}

def fetch_month_availability(facility_id: str, month_start_iso: str, session: requests.Session, max_retries: int = 3) -> Optional[dict]:
    url = f"https://www.recreation.gov/api/camps/availability/campground/{facility_id}/month"
    for attempt in range(max_retries):
        try:
            resp = session.get(url, params={"start_date": month_start_iso}, timeout=10)
            if resp.status_code == 200:
                return resp.json()
            elif resp.status_code == 429:
                # Rate limit hit: sleep and retry
                time.sleep(1.0 + random.uniform(0.5, 1.5) * (attempt + 1))
            elif resp.status_code in [404, 400]:
                return None
        except Exception:
            time.sleep(0.5)
    return None

def check_campground(
    campground: Campground,
    target_iso_keys: List[str],
    month_starts: Set[str],
    session: Optional[requests.Session] = None,
    site_type_filter: Optional[str] = None
) -> CampgroundAvailability:
    sess = session or requests.Session()
    sess.headers.update(HEADERS)

    combined_campsites: Dict[str, dict] = {}
    
    for month_start in month_starts:
        month_data = fetch_month_availability(campground.facility_id, month_start, sess)
        if not month_data or "campsites" not in month_data:
            continue
            
        for site_id, sdata in month_data["campsites"].items():
            if site_id not in combined_campsites:
                combined_campsites[site_id] = {
                    "site": sdata.get("site"),
                    "loop": sdata.get("loop", ""),
                    "campsite_type": sdata.get("campsite_type", "STANDARD"),
                    "max_num_people": sdata.get("max_num_people"),
                    "min_num_people": sdata.get("min_num_people"),
                    "type_of_use": sdata.get("type_of_use"),
                    "availabilities": {}
                }
            combined_campsites[site_id]["availabilities"].update(sdata.get("availabilities", {}))

    if not combined_campsites:
        return CampgroundAvailability(
            campground=campground,
            error="No campsite availability returned by Recreation.gov"
        )

    avail_sites: List[Campsite] = []
    fcfs_sites: List[Campsite] = []
    reserved_count = 0
    not_reservable_count = 0

    st_filter = site_type_filter.lower().strip() if site_type_filter else None

    for site_id, sdata in combined_campsites.items():
        c_type = sdata.get("campsite_type", "STANDARD")
        if st_filter:
            if st_filter not in c_type.lower() and st_filter not in sdata.get("type_of_use", "").lower():
                continue

        avails = sdata.get("availabilities", {})
        statuses = {d: avails.get(d, "Not Available") for d in target_iso_keys}

        is_all_avail = all(statuses.get(d) == "Available" for d in target_iso_keys)
        is_fcfs = any(statuses.get(d) == "Open" for d in target_iso_keys)

        site_obj = Campsite(
            site_id=str(site_id),
            site_number=str(sdata.get("site") or site_id),
            loop=str(sdata.get("loop") or ""),
            campsite_type=c_type,
            max_num_people=sdata.get("max_num_people"),
            min_num_people=sdata.get("min_num_people"),
            type_of_use=sdata.get("type_of_use"),
            statuses=statuses,
            is_available=is_all_avail,
            is_fcfs=is_fcfs
        )

        if is_all_avail:
            avail_sites.append(site_obj)
        elif is_fcfs:
            fcfs_sites.append(site_obj)
        elif any(statuses.get(d) == "Reserved" for d in target_iso_keys):
            reserved_count += 1
        else:
            not_reservable_count += 1

    return CampgroundAvailability(
        campground=campground,
        total_sites=len(combined_campsites),
        available_sites_count=len(avail_sites),
        fcfs_sites_count=len(fcfs_sites),
        reserved_sites_count=reserved_count,
        not_reservable_count=not_reservable_count,
        available_campsites=avail_sites,
        fcfs_campsites=fcfs_sites
    )

def scan_campgrounds(
    campgrounds: List[Campground],
    target_iso_keys: List[str],
    month_starts: Set[str],
    site_type_filter: Optional[str] = None,
    max_workers: int = 5,
    on_progress: Optional[Callable[[int, int], None]] = None
) -> List[CampgroundAvailability]:
    session = requests.Session()
    session.headers.update(HEADERS)
    
    results = []
    total = len(campgrounds)
    completed = 0

    def task(cg):
        # Small random delay to prevent bursting
        time.sleep(random.uniform(0.02, 0.08))
        return check_campground(cg, target_iso_keys, month_starts, session, site_type_filter)

    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_map = {executor.submit(task, cg): cg for cg in campgrounds}
        for future in concurrent.futures.as_completed(future_map):
            try:
                res = future.result()
                results.append(res)
            except Exception as e:
                cg = future_map[future]
                results.append(CampgroundAvailability(campground=cg, error=str(e)))
            
            completed += 1
            if on_progress:
                on_progress(completed, total)

    results.sort(key=lambda x: (-x.available_sites_count, x.campground.region, x.campground.name))
    return results
