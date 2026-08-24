"""
Date utilities for parsing weekend and custom date requests
"""
import re
from datetime import datetime, timedelta, timezone
from typing import List, Tuple, Set

def get_current_date() -> datetime:
    return datetime.now(timezone.utc)

def calculate_weekend_dates(offset_weeks: int = 0, nights: int = 2) -> Tuple[datetime, List[datetime]]:
    """
    Calculate start date and list of check-in dates for a weekend.
    offset_weeks = 0: this upcoming weekend
    offset_weeks = 1: next weekend
    """
    now = get_current_date()
    today_weekday = now.weekday() # 0 = Monday, 4 = Friday, 5 = Saturday, 6 = Sunday
    
    if offset_weeks == 0:
        if today_weekday == 4: # Today is Friday
            start_date = now.replace(hour=0, minute=0, second=0, microsecond=0)
        elif today_weekday == 5: # Today is Saturday
            start_date = (now - timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
        elif today_weekday == 6: # Today is Sunday -> look ahead to next Friday
            days_ahead = 5
            start_date = (now + timedelta(days=days_ahead)).replace(hour=0, minute=0, second=0, microsecond=0)
        else: # Monday to Thursday -> coming Friday
            days_ahead = 4 - today_weekday
            start_date = (now + timedelta(days=days_ahead)).replace(hour=0, minute=0, second=0, microsecond=0)
    else:
        # offset_weeks >= 1
        if today_weekday <= 4:
            days_to_this_friday = 4 - today_weekday
        else:
            days_to_this_friday = 4 - today_weekday + 7
        total_days_ahead = days_to_this_friday + ((offset_weeks - 1) * 7) if today_weekday > 4 else days_to_this_friday + (offset_weeks * 7)
        start_date = (now + timedelta(days=total_days_ahead)).replace(hour=0, minute=0, second=0, microsecond=0)

    dates = [start_date + timedelta(days=i) for i in range(nights)]
    return start_date, dates

def parse_target_dates(date_str: str = None, weekend_str: str = None, nights: int = 2) -> Tuple[str, List[str], Set[str]]:
    """
    Returns:
    - readable_label: e.g. "Fri Aug 28 - Sun Aug 30, 2026 (2 nights)"
    - target_iso_keys: ["2026-08-28T00:00:00Z", "2026-08-29T00:00:00Z"]
    - month_starts: ["2026-08-01T00:00:00.000Z"]
    """
    if date_str:
        # Custom start date: YYYY-MM-DD
        try:
            start_dt = datetime.strptime(date_str.strip(), "%Y-%m-%d").replace(tzinfo=timezone.utc)
        except ValueError:
            raise ValueError(f"Invalid date format '{date_str}'. Expected YYYY-MM-DD (e.g. 2026-09-04)")
        dt_list = [start_dt + timedelta(days=i) for i in range(nights)]
    else:
        # Weekend shortcut
        w_clean = (weekend_str or "this").lower().strip()
        offset = None

        if w_clean in ["this", "this-weekend", "current", "0"]:
            offset = 0
        elif w_clean in ["next", "next-weekend", "1", "1w", "1-week", "in-1-week", "in-1-weeks"]:
            offset = 1
        else:
            # Check pattern like in-2-weeks, 2w, 2-weeks, 3, etc.
            match = re.search(r"(\d+)", w_clean)
            if match:
                offset = int(match.group(1))
            else:
                # Maybe user passed a date string to --weekend
                try:
                    start_dt = datetime.strptime(w_clean, "%Y-%m-%d").replace(tzinfo=timezone.utc)
                    dt_list = [start_dt + timedelta(days=i) for i in range(nights)]
                    offset = None
                except ValueError:
                    raise ValueError(f"Unknown weekend option '{weekend_str}'. Use 'this', 'next', 'in-2-weeks', or 'YYYY-MM-DD'.")

        if offset is not None:
            _, dt_list = calculate_weekend_dates(offset_weeks=offset, nights=nights)

    target_iso_keys = [dt.strftime("%Y-%m-%dT00:00:00Z") for dt in dt_list]
    
    # Months needed
    month_starts = set()
    for dt in dt_list:
        m_dt = dt.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        month_starts.add(m_dt.strftime("%Y-%m-%dT00:00:00.000Z"))

    # Human readable label
    start_fmt = dt_list[0].strftime("%a, %b %d")
    checkout_dt = dt_list[-1] + timedelta(days=1)
    end_fmt = checkout_dt.strftime("%a, %b %d, %Y")
    label = f"{start_fmt} - {end_fmt} ({nights} night{'s' if nights > 1 else ''})"

    return label, target_iso_keys, month_starts
