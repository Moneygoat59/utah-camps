# 🏕️ Utah Campsite Weekend Finder (`utah-camps`)

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python: 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)

A fast, concurrent CLI tool to scan real-time campsite availability across Utah's public lands (Recreation.gov, USFS, BLM, NPS) in seconds.

---

## ⚡ Features

- **⚡ Blazing Fast Live Scanner:** Multi-threaded checks query 100+ campgrounds across Recreation.gov in under 2 seconds with automatic rate-limit backoff.
- **📍 Intelligent Region & Proximity Search:** Pre-indexed catalog of 355 Utah campgrounds across 16 geographic recreation zones + radius search near cities (e.g. Provo, SLC, Moab, Vernal).
- **📅 Flexible Date Parser:** Handles natural date shortcuts (`this`, `next`, `in-2-weeks`), custom check-in dates (`YYYY-MM-DD`), and multi-night stays across month boundaries.
- **⛺ Deep Campsite Breakdown:** Identifies exact open site numbers, campsite types (Tent, RV, Group, Cabin), and direct booking links.
- **📊 4-Week Availability Forecast:** Inspect 4-week availability breakdown for any single campground with `utah-camps show <name|id>`.
- **💾 Export Support:** Seamless JSON (`--json`) and CSV (`--csv <file>`) export ready for scripts, data analysis, or mapping.

---

## 🚀 Installation

### Option 1: Install from GitHub with pip

```bash
pip install git+https://github.com/Moneygoat59/utah-camps.git
```

### Option 2: Clone and Install Locally

```bash
git clone https://github.com/Moneygoat59/utah-camps.git
cd utah-camps
pip install -e .
```

---

## 📖 Usage & Examples

### 1. Scan for Open Sites

```bash
# Scan all of Utah for next weekend
utah-camps

# Scan a specific region (e.g. Uintas, Wasatch, Moab, Zion, Bryce, Fishlake)
utah-camps check -r uintas
utah-camps check -r moab

# Proximity search within radius of a city (e.g. 35 miles of Provo or Salt Lake City)
utah-camps check --near provo --radius 35
utah-camps check --near slc --radius 40

# Scan for a specific weekend offset
utah-camps check -w this
utah-camps check -w next
utah-camps check -w in-2-weeks
utah-camps check -w in-3-weeks

# Custom check-in date and duration (e.g. 3 nights starting Sep 18, 2026)
utah-camps check -d 2026-09-18 -n 3 -r uintas

# Filter by campsite type (tent, rv, group, cabin)
utah-camps check -r wasatch -t tent
```

### 2. Campground Deep-Dive (4-Week Breakdown)

```bash
# View 4-week availability breakdown for a campground
utah-camps show "Devils Garden"
utah-camps show 234059
```

### 3. Browse Utah Campground Directory

```bash
# List all indexed campgrounds in a region
utah-camps list -r moab

# List all campgrounds within 30 miles of Logan
utah-camps list --near logan --radius 30

# List all 16 Utah camping regions
utah-camps regions
```

### 4. Data Export

```bash
# Export results to CSV
utah-camps check -r uintas --csv uintas_open.csv

# Output results as JSON
utah-camps check -r moab --json
```

### 5. Refresh Catalog Data

```bash
# Re-crawl and update Utah campgrounds catalog from Recreation.gov
utah-camps refresh
```

---

## 🗺️ Supported Utah Camping Regions

| Region | Description / Key Areas |
| :--- | :--- |
| **High Uintas** | Mirror Lake Highway, Moon Lake, Granddaddy Basin, Kamas |
| **Wasatch Front & Back** | Cottonwood Canyons, American Fork, Heber, Midway, Millcreek |
| **Moab / Arches / Canyonlands** | Devils Garden, Sand Flats, Dead Horse Point, Castle Valley |
| **Zion / St. George** | Watchman, South, Kolob Canyons, Snow Canyon |
| **Bryce / Escalante** | Sunset, North, Calf Creek, Hole-in-the-Rock |
| **Flaming Gorge / Ashley NF** | Manila, Dutch John, Red Canyon, Green River |
| **Manti-La Sal** | Skyline Drive, Joe's Valley, Ferron, Huntington Canyon |
| **Fishlake NF / Central UT** | Fish Lake, Pando, Richfield, Salina |
| **Dixie NF / SW Utah** | Duck Creek, Navajo Lake, Pine Valley, Cedar Breaks |
| **Bear Lake / Logan** | Logan Canyon, Tony Grove, Garden City |
| **Capitol Reef** | Fruita, Torrey, Cathedral Valley |
| **San Juan / Bears Ears** | Comb Wash, Monticello, Blanding |
| **San Rafael Swell** | Goblin Valley, Wedge Overlook, Buckhorn Wash |
| **Dinosaur / Vernal** | Split Mountain, Green River, Jones Hole |
| **Lake Powell / Glen Canyon** | Wahweap, Bullfrog, Halls Crossing |

---

## 🧪 Running Tests

```bash
python3 -m unittest discover -s tests
```

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
