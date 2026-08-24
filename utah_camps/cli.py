"""
Command Line Interface for Utah Campsite Weekend Finder
"""
import argparse
import os
import sys
import time

from .catalog import load_catalog, filter_campgrounds, get_regions
from .date_utils import parse_target_dates, get_current_date
from .availability import scan_campgrounds, check_campground
from .formatter import (
    print_banner, print_scan_summary, export_json, export_csv,
    BOLD, CYAN, GREEN, YELLOW, RED, DIM, RESET, MAGENTA, BLUE
)

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="utah-camps",
        description="🏕️ Utah Campsite Weekend Finder - Find open campsites in Utah public lands in seconds."
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Available subcommands")

    # Command: check (default)
    check_p = subparsers.add_parser("check", help="Scan Utah campgrounds for open weekend or custom dates")
    check_p.add_argument("-w", "--weekend", default="next", help="Weekend shortcut: 'this', 'next', 'in-2-weeks', 'in-3-weeks', 'in-4-weeks' (default: 'next')")
    check_p.add_argument("-d", "--date", help="Custom check-in start date (YYYY-MM-DD)")
    check_p.add_argument("-n", "--nights", type=int, default=2, help="Number of consecutive nights (default: 2)")
    check_p.add_argument("--near", help="Search near a city or landmark (e.g. 'provo', 'slc', 'moab', 'heber', '40.23,-111.65')")
    check_p.add_argument("--radius", type=float, default=45.0, help="Search radius in miles when using --near (default: 45.0)")
    check_p.add_argument("-r", "--region", help="Filter by region (e.g. uintas, wasatch, moab, zion, bryce, fishlake, manti, flaming-gorge)")
    check_p.add_argument("-q", "--search", help="Search text in campground name, city, or forest")
    check_p.add_argument("-t", "--type", dest="site_type", help="Filter by campsite type (e.g. tent, rv, standard, group, cabin)")
    check_p.add_argument("-m", "--min-sites", type=int, default=1, help="Minimum available sites per campground (default: 1)")
    check_p.add_argument("--agency", help="Filter by agency (e.g. USFS, NPS, BLM)")
    check_p.add_argument("--all", action="store_true", help="Show all scanned campgrounds including fully booked ones")
    check_p.add_argument("--workers", type=int, default=6, help="Number of concurrent request workers (default: 6)")
    check_p.add_argument("--json", action="store_true", help="Output results in JSON format")
    check_p.add_argument("--csv", help="Export results to a CSV file path")

    # Command: list
    list_p = subparsers.add_parser("list", help="List all indexed Utah campgrounds")
    list_p.add_argument("--near", help="List campgrounds near a city (e.g. provo, slc, moab)")
    list_p.add_argument("--radius", type=float, default=45.0, help="Search radius in miles (default: 45.0)")
    list_p.add_argument("-r", "--region", help="Filter by region")
    list_p.add_argument("-q", "--search", help="Search query")
    list_p.add_argument("--agency", help="Filter by agency (USFS, NPS, BLM)")
    list_p.add_argument("--all", action="store_true", help="Include non-reservable / walk-in only campgrounds")

    # Command: show
    show_p = subparsers.add_parser("show", help="Show full details and 4-week availability for a single campground")
    show_p.add_argument("facility_id", help="Recreation.gov Facility ID or campground name")

    # Command: regions
    subparsers.add_parser("regions", help="List all available Utah regions and campground counts")

    # Command: refresh
    subparsers.add_parser("refresh", help="Re-crawl and update Utah campgrounds catalog from Recreation.gov")

    return parser

def handle_check(args):
    try:
        target_label, target_iso_keys, month_starts = parse_target_dates(
            date_str=args.date,
            weekend_str=args.weekend,
            nights=args.nights
        )
    except ValueError as e:
        print(f"{RED}Error:{RESET} {e}")
        sys.exit(1)

    catalog = load_catalog()
    if not catalog:
        print(f"{RED}Error:{RESET} No campgrounds found in catalog. Run 'utah-camps refresh' first.")
        sys.exit(1)

    filtered_camps, location_label = filter_campgrounds(
        catalog=catalog,
        query=args.search,
        region=args.region,
        near=args.near,
        max_radius_miles=args.radius,
        agency=args.agency,
        reservable_only=not args.all
    )

    if not filtered_camps:
        print(f"{YELLOW}⚠️  No campgrounds matched your filters (near: {args.near}, region: {args.region}, search: {args.search}).{RESET}")
        print(f"Run {CYAN}utah-camps regions{RESET} or {CYAN}utah-camps list{RESET} to see available options.")
        sys.exit(0)

    loc_str = f" near {location_label}" if location_label else ""
    if not args.json:
        print_banner()
        print(f"{BOLD}🔍 Scanning {len(filtered_camps)} Utah campgrounds{loc_str} for {CYAN}{target_label}{RESET}...")

    t0 = time.time()
    results = scan_campgrounds(
        campgrounds=filtered_camps,
        target_iso_keys=target_iso_keys,
        month_starts=month_starts,
        site_type_filter=args.site_type,
        max_workers=args.workers
    )
    dur = time.time() - t0

    if args.json:
        print(export_json(results, target_label))
        return

    if args.csv:
        csv_data = export_csv(results)
        with open(args.csv, "w", encoding="utf-8") as f:
            f.write(csv_data)
        print(f"\n{GREEN}💾 Exported {len(results)} results to {args.csv}{RESET}")

    print_scan_summary(
        results=results,
        target_label=target_label,
        duration_sec=dur,
        region_filter=args.region,
        location_label=location_label,
        show_all=args.all,
        min_sites=args.min_sites
    )

def handle_list(args):
    catalog = load_catalog()
    filtered, location_label = filter_campgrounds(
        catalog=catalog,
        query=args.search,
        region=args.region,
        near=args.near,
        max_radius_miles=args.radius,
        agency=args.agency,
        reservable_only=not args.all
    )

    title_loc = f" near {location_label} (within {args.radius} mi)" if location_label else ""
    print(f"\n{BOLD}{CYAN}🏕️  UTAH CAMPGROUND DIRECTORY ({len(filtered)} campgrounds{title_loc}){RESET}\n")
    print(f"{'ID':<10} {'Campground Name':<30} {'Dist':<9} {'Region':<22} {'Parent Area'}")
    print(f"{'-'*95}")
    for c in filtered:
        dist_str = f"{c.distance_miles:.1f} mi" if getattr(c, 'distance_miles', None) is not None else "-"
        p_name = c.parent_name or c.org_name or ""
        print(f"{c.facility_id:<10} {c.name[:28]:<30} {dist_str:<9} {c.region[:20]:<22} {p_name[:20]}")
    print()

def handle_regions(args):
    catalog = load_catalog()
    reg_counts = get_regions(catalog)
    print(f"\n{BOLD}{MAGENTA}📍 UTAH CAMPING REGIONS ({len(reg_counts)} regions, {len(catalog)} campgrounds){RESET}\n")
    for reg, count in reg_counts.items():
        print(f"  • {BOLD}{reg:<30}{RESET} {GREEN}{count:3d} campgrounds{RESET}")
    print(f"\n{DIM}Filter using: utah-camps check --region '<region_name>' or utah-camps check --near '<city>'{RESET}\n")

def handle_show(args):
    catalog = load_catalog()
    target_id = args.facility_id.strip()
    
    match = next((c for c in catalog if c.facility_id == target_id), None)
    if not match:
        matches = [c for c in catalog if target_id.lower() in c.name.lower()]
        if matches:
            match = matches[0]
        else:
            print(f"{RED}Error:{RESET} Could not find campground '{target_id}' in catalog.")
            return

    now = get_current_date()
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0).strftime("%Y-%m-%dT00:00:00.000Z")
    
    print(f"\n{BOLD}{CYAN}🏕️  {match.name}{RESET}")
    print(f"📍 Region: {match.region} | Parent: {match.parent_name} | Agency: {match.org_name}")
    print(f"🔗 Booking URL: {BLUE}{match.booking_url}{RESET}")
    print(f"{DIM}Fetching live availability...{RESET}")

    import requests
    sess = requests.Session()
    sess.headers.update({"User-Agent": "Mozilla/5.0 (X11; Linux x86_64; rv:120.0) Gecko/20100101 Firefox/120.0"})
    url = f"https://www.recreation.gov/api/camps/availability/campground/{match.facility_id}/month"
    resp = sess.get(url, params={"start_date": month_start}, timeout=10)
    
    if resp.status_code != 200:
        print(f"{RED}Failed to fetch availability (status {resp.status_code}){RESET}")
        return

    data = resp.json()
    campsites = data.get("campsites", {})
    print(f"📊 Total Campsites: {len(campsites)}\n")
    
    for offset in range(4):
        label, iso_keys, m_starts = parse_target_dates(weekend_str=f"in-{offset}-weeks" if offset > 0 else "this", nights=2)
        res = check_campground(match, iso_keys, m_starts, sess)
        status_color = GREEN if res.available_sites_count > 0 else RED
        print(f"  {BOLD}{label:<35}{RESET} -> {status_color}{res.available_sites_count} sites open{RESET} / {res.total_sites} total")
        if res.available_sites_count > 0:
            site_nums = ", ".join([s.site_number for s in res.available_campsites[:10]])
            print(f"     Open sites: {site_nums}")
    print()

def main():
    parser = build_parser()
    
    if len(sys.argv) == 1:
        args = parser.parse_args(["check"])
    elif sys.argv[1] not in ["check", "list", "show", "regions", "refresh", "-h", "--help"]:
        args = parser.parse_args(["check"] + sys.argv[1:])
    else:
        args = parser.parse_args()

    if args.command == "check":
        handle_check(args)
    elif args.command == "list":
        handle_list(args)
    elif args.command == "show":
        handle_show(args)
    elif args.command == "regions":
        handle_regions(args)
    elif args.command == "refresh":
        print("Refreshing catalog from Recreation.gov...")
        from .crawler import refresh_catalog_file
        refresh_catalog_file()

if __name__ == "__main__":
    main()
