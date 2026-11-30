from dataclasses import dataclass
from datetime import date
from uuid import UUID


@dataclass(frozen=True, kw_only=True)
class ZoneIncident:
    id: UUID
    source: str
    category: str
    description: str | None
    incident_date: date
    location: dict


@dataclass(frozen=True, kw_only=True)
class RiskZone:
    id: UUID
    geometry: dict
    marker_location: dict
    categories: tuple[str, ...]
    sources: tuple[str, ...]
    incidents: tuple[ZoneIncident, ...]
