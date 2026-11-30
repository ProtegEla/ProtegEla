from pydantic import BaseModel
from src.modules.routes.contracts import (
    RoutePoint as RoutePoint,
    RouteCalculate as RouteCalculate,
    RouteGeometry as RouteGeometry,
    RouteStep as RouteStep,
    RouteLeg as RouteLeg,
    RouteRisk as RouteRisk,
    WalkingRoute as WalkingRoute,
    RouteComparison as RouteComparison,
    CalculatedRoutes as CalculatedRoutes,
)

class RouteCalculateResponse(BaseModel):
    data: CalculatedRoutes
