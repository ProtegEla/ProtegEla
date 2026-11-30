"""Contrato comum de paginação nos serviços, antes de acessar persistência."""

from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import BusinessRuleException
from src.core.pagination import validate_pagination
from src.modules.comments.service import CommentService
from src.modules.history.service import HistoryService
from src.modules.risk_zones.service import RiskZoneService
from src.modules.users.service import list_activity


@pytest.mark.anyio
@pytest.mark.parametrize("module", ["comments", "history", "risk_zones", "users"])
@pytest.mark.parametrize(
    "page,page_size",
    [
        (0, 20),
        (1, 0),
        (1, 101),
        (True, 20),
        (1, False),
        (1.0, 20),
        (1, "20"),
        (None, 20),
    ],
)
async def test_invalid_pagination_preserves_error_without_database_access(
    module, page, page_size
):
    session = AsyncMock(spec=AsyncSession)
    identity = uuid4()
    calls = {
        "comments": lambda: CommentService(session).list(
            identity, page=page, page_size=page_size
        ),
        "history": lambda: HistoryService(session).list(
            identity, "search", page=page, page_size=page_size
        ),
        "risk_zones": lambda: RiskZoneService(session).incidents(
            identity, page=page, page_size=page_size
        ),
        "users": lambda: list_activity(
            session, identity, page=page, page_size=page_size
        ),
    }

    with pytest.raises(BusinessRuleException) as error:
        await calls[module]()

    assert error.value.code == "VALIDATION_ERROR"
    assert error.value.status_code == 422
    assert error.value.message == "Paginação inválida."
    assert error.value.details == []
    assert session.mock_calls == []


@pytest.mark.parametrize("page,page_size", [(1, 1), (1, 100), (1000000, 20)])
def test_pagination_accepts_boundaries_without_capping_page_number(page, page_size):
    validate_pagination(page, page_size)
