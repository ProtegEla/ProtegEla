"""Contrato e validação comuns às coleções paginadas."""

from pydantic import BaseModel

from src.core.exceptions import BusinessRuleException


class PageMeta(BaseModel):
    page: int
    page_size: int
    total_records: int


def validate_pagination(page: int, page_size: int) -> None:
    if (
        type(page) is not int
        or type(page_size) is not int
        or page < 1
        or not 1 <= page_size <= 100
    ):
        raise BusinessRuleException("Paginação inválida.", code="VALIDATION_ERROR")
