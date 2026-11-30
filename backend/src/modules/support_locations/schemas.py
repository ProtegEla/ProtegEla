from pydantic import BaseModel
from src.modules.support_locations.contracts import (
    SupportLocation as SupportLocation,
    SupportLocationWithDistance as SupportLocationWithDistance,
)

class NearbySupportLocationsResponse(BaseModel):
    """Modelo para a resposta dos locais de distância próximos."""

    data: list[SupportLocationWithDistance]