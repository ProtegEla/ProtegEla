from dataclasses import dataclass
from datetime import date, datetime, time
from enum import Enum
from uuid import UUID


class ReportCategory(str, Enum):
    ASSEDIO = "Assédio"
    VIOLENCIA = "Violência"
    FURTO = "Furto"
    MA_ILUMINACAO = "Má iluminação"


class IncidentPeriod(str, Enum):
    MADRUGADA = "madrugada"
    MANHA = "manha"
    TARDE = "tarde"
    NOITE = "noite"


@dataclass(frozen=True, kw_only=True)
class CreateReportData:
    latitude: float
    longitude: float
    category: ReportCategory
    incident_date: date
    incident_period: IncidentPeriod
    is_anonymous: bool
    address_reference: str | None = None
    description: str | None = None
    incident_time: time | None = None


@dataclass(frozen=True, kw_only=True)
class ReportDetails:
    """Projeção pública sem identidade interna, denúncias ou estado de moderação."""

    id: UUID
    latitude: float
    longitude: float
    address_reference: str | None
    category: ReportCategory
    description: str | None
    incident_date: date
    incident_period: IncidentPeriod
    incident_time: time | None
    is_anonymous: bool
    created_at: datetime
    confirmations_count: int
