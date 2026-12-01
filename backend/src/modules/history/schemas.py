from pydantic import BaseModel
from typing import Generic, TypeVar
from src.core.pagination import PageMeta
from src.modules.history.contracts import (
    SearchCreate as SearchCreate,
    RouteHistoryCreate as RouteHistoryCreate,
    HistoryIdentity as HistoryIdentity,
    SearchRead as SearchRead,
    RouteHistoryRead as RouteHistoryRead,
)

T = TypeVar("T")


class HistoryResponse(BaseModel, Generic[T]):
    data: T


class HistoryPage(BaseModel, Generic[T]):
    data: list[T]
    meta: PageMeta
