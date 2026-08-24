"""
Terminal and export formatters for campsite availability results
"""
import csv
import json
import io
from typing import List, Optional
from .models import CampgroundAvailability

# ANSI Color codes
BOLD = "\033[1m"
DIM = "\033[2m"
GREEN = "\033[32m"
CYAN = "\033[36m"
YELLOW = "\033[33m"
RED = "\033[31m"
BLUE = "\033[34m"
MAGENTA = "\033[35m"
RESET = "\033[0m"

def format_badge(avail_count: int, total: int, fcfs_count: int = 0) -> str:
    if avail_count > 0:
        return f"{GREEN}{BOLD}[ {avail_count:2d} AVAILABLE / {total:2d} ]{RESET}"
    elif fcfs_count > 0:
        return f"{YELLOW}{BOLD}[ {fcfs_count:2d} FCFS / WALK-IN ]{RESET}"
    else:
        return f"{RED}{DIM}[ FULL / 0 AVAILABLE ]{RESET}"

def print_banner():
    banner = f"""{CYAN}{BOLD}
╔═══════════════════════════════════════════════════════════════════╗
║             🏕️  UTAH CAMPSITE WEEKEND FINDER                     ║
║         Real-time availability scanner for Utah public lands      ║
╚═══════════════════════════════════════════════════════════════════╝{RESET}"""
    print(banner)

def print_scan_summary(
    results: List[CampgroundAvailability],
    target_label: str,
    duration_sec: float,
    region_filter: Optional[str] = None,
    location_label: Optional[str] = None,
    show_all: bool = False,
    min_sites: int = 1
):
    print(f"\n{BOLD}📅 Target Window:{RESET} {CYAN}{target_label}{RESET}")
    if location_label:
        print(f"{BOLD}📍 Location:{RESET} {YELLOW}Within radius of {location_label}{RESET}")
    if region_filter:
        print(f"{BOLD}📍 Region Filter:{RESET} {YELLOW}{region_filter}{RESET}")
    print(f"{DIM}⚡ Scanned {len(results)} campgrounds in {duration_sec:.2f} seconds{RESET}\n")

    display_results = [
        r for r in results 
        if (r.available_sites_count >= min_sites) or (show_all) or (r.fcfs_sites_count > 0 and not show_all and min_sites == 0)
    ]

    total_avail_sites = sum(r.available_sites_count for r in results)
    camps_with_avail = sum(1 for r in results if r.available_sites_count > 0)
    total_fcfs_sites = sum(r.fcfs_sites_count for r in results)

    if not display_results or (not show_all and camps_with_avail == 0):
        print(f"{YELLOW}⚠️  No campgrounds found with open reservable sites for this window.{RESET}")
        print(f"{DIM}💡 Tip: Try checking another weekend with '-w in-2-weeks', or use '--all' to view full campgrounds.{RESET}\n")
        return

    # If location is specified, order by distance
    has_distance = any(getattr(r.campground, 'distance_miles', None) is not None for r in display_results)

    print(f"{'='*75}")
    print(f"{BOLD}{GREEN}✨ FOUND {total_avail_sites} AVAILABLE SITES ACROSS {camps_with_avail} CAMPGROUNDS{RESET}")
    if total_fcfs_sites > 0:
        print(f"{DIM}ℹ️  Also found {total_fcfs_sites} First-Come, First-Served / Walk-In sites{RESET}")
    print(f"{'='*75}\n")

    if has_distance:
        # Sort by distance
        sorted_results = sorted(display_results, key=lambda x: (
            -1 if x.available_sites_count > 0 else 1,
            getattr(x.campground, 'distance_miles', 999) or 999
        ))
        
        for r in sorted_results:
            cg = r.campground
            badge = format_badge(r.available_sites_count, r.total_sites, r.fcfs_sites_count)
            dist_str = f" {YELLOW}[ 📍 {cg.distance_miles:.1f} mi ]{RESET}" if getattr(cg, 'distance_miles', None) is not None else ""
            parent_info = f" • {cg.parent_name}" if cg.parent_name else ""
            org_info = f" [{cg.org_name}]" if cg.org_name else ""

            print(f"{badge}{dist_str} {BOLD}{CYAN}{cg.name}{RESET}{DIM}{parent_info}{org_info}{RESET}")
            print(f"   🔗 Booking: {BLUE}https://www.recreation.gov/camping/campgrounds/{cg.facility_id}{RESET}")

            if r.available_campsites:
                sites_by_type = {}
                for s in r.available_campsites:
                    t = s.campsite_type
                    if t not in sites_by_type:
                        sites_by_type[t] = []
                    sites_by_type[t].append(s.site_number)

                site_summary_parts = []
                for stype, snums in sites_by_type.items():
                    nums_str = ", ".join(snums[:8])
                    if len(snums) > 8:
                        nums_str += f" (+{len(snums)-8} more)"
                    site_summary_parts.append(f"{stype}: {GREEN}{nums_str}{RESET}")
                
                print(f"   ⛺ Open Sites: {' | '.join(site_summary_parts)}")
            elif r.error:
                print(f"   ⚠️ {DIM}{r.error}{RESET}")
            print()
    else:
        # Group by Region
        by_region = {}
        for r in display_results:
            reg = r.campground.region
            if reg not in by_region:
                by_region[reg] = []
            by_region[reg].append(r)

        for region, cg_list in by_region.items():
            reg_avail_count = sum(r.available_sites_count for r in cg_list)
            print(f"\n{MAGENTA}{BOLD}📍 {region.upper()}{RESET} {DIM}({reg_avail_count} open spots){RESET}")
            print(f"{'-'*75}")

            for r in cg_list:
                cg = r.campground
                badge = format_badge(r.available_sites_count, r.total_sites, r.fcfs_sites_count)
                parent_info = f" • {cg.parent_name}" if cg.parent_name else ""
                org_info = f" [{cg.org_name}]" if cg.org_name else ""

                print(f"{badge} {BOLD}{CYAN}{cg.name}{RESET}{DIM}{parent_info}{org_info}{RESET}")
                print(f"   🔗 Booking: {BLUE}https://www.recreation.gov/camping/campgrounds/{cg.facility_id}{RESET}")

                if r.available_campsites:
                    sites_by_type = {}
                    for s in r.available_campsites:
                        t = s.campsite_type
                        if t not in sites_by_type:
                            sites_by_type[t] = []
                        sites_by_type[t].append(s.site_number)

                    site_summary_parts = []
                    for stype, snums in sites_by_type.items():
                        nums_str = ", ".join(snums[:8])
                        if len(snums) > 8:
                            nums_str += f" (+{len(snums)-8} more)"
                        site_summary_parts.append(f"{stype}: {GREEN}{nums_str}{RESET}")
                    
                    print(f"   ⛺ Open Sites: {' | '.join(site_summary_parts)}")
                elif r.error:
                    print(f"   ⚠️ {DIM}{r.error}{RESET}")
                print()

def export_json(results: List[CampgroundAvailability], target_label: str) -> str:
    data = {
        "target_window": target_label,
        "total_campgrounds_scanned": len(results),
        "results": [
            {
                "facility_id": r.campground.facility_id,
                "name": r.campground.name,
                "region": r.campground.region,
                "distance_miles": getattr(r.campground, 'distance_miles', None),
                "parent_name": r.campground.parent_name,
                "org_name": r.campground.org_name,
                "total_sites": r.total_sites,
                "available_sites_count": r.available_sites_count,
                "fcfs_sites_count": r.fcfs_sites_count,
                "booking_url": r.campground.booking_url,
                "available_campsites": [
                    {
                        "site_id": s.site_id,
                        "site_number": s.site_number,
                        "loop": s.loop,
                        "campsite_type": s.campsite_type,
                        "max_num_people": s.max_num_people
                    }
                    for s in r.available_campsites
                ]
            }
            for r in results
        ]
    }
    return json.dumps(data, indent=2)

def export_csv(results: List[CampgroundAvailability]) -> str:
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Facility ID", "Campground Name", "Distance (mi)", "Region", "Parent Area", 
        "Agency", "Total Sites", "Available Sites", "FCFS Sites", 
        "Booking URL", "Available Site Numbers"
    ])
    for r in results:
        site_nums = "; ".join([s.site_number for s in r.available_campsites])
        dist = getattr(r.campground, 'distance_miles', "")
        writer.writerow([
            r.campground.facility_id,
            r.campground.name,
            f"{dist:.1f}" if isinstance(dist, (int, float)) else "",
            r.campground.region,
            r.campground.parent_name or "",
            r.campground.org_name or "",
            r.total_sites,
            r.available_sites_count,
            r.fcfs_sites_count,
            r.campground.booking_url,
            site_nums
        ])
    return output.getvalue()
