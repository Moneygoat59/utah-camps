"""
Data models for Utah Campsite Availability CLI
"""
from dataclasses import dataclass, field
from typing import List, Dict, Optional

@dataclass
class Campground:
    facility_id: str
    name: str
    parent_name: Optional[str]
    org_name: Optional[str]
    region: str
    city: Optional[str]
    state: str
    latitude: Optional[float]
    longitude: Optional[float]
    reservable: bool
    booking_url: str
    preview_image: Optional[str] = None

@dataclass
class Campsite:
    site_id: str
    site_number: str
    loop: str
    campsite_type: str
    max_num_people: Optional[int]
    min_num_people: Optional[int]
    type_of_use: Optional[str]
    statuses: Dict[str, str] = field(default_factory=dict) # date -> status
    is_available: bool = False
    is_fcfs: bool = False

@dataclass
class CampgroundAvailability:
    campground: Campground
    total_sites: int = 0
    available_sites_count: int = 0
    fcfs_sites_count: int = 0
    reserved_sites_count: int = 0
    not_reservable_count: int = 0
    available_campsites: List[Campsite] = field(default_factory=list)
    fcfs_campsites: List[Campsite] = field(default_factory=list)
    error: Optional[str] = None

    @property
    def has_availability(self) -> bool:
        return self.available_sites_count > 0
