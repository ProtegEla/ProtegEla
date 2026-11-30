"""Acesso público a visibilidade e limpeza; sem commit ou retorno de ORM."""

from uuid import UUID
from sqlalchemy import select, delete, update
from src.core.exceptions import BusinessRuleException, EntityNotFoundException
from src.modules.reports.models import Report, ReportInteraction


class ReportAccess:
    def __init__(self, session):
        self.session = session

    async def require_visible(self, report_id, *, lock=False):
        if not isinstance(report_id, UUID) or report_id.version != 4:
            raise BusinessRuleException(
                "Informe um UUID v4 válido.",
                code="VALIDATION_ERROR",
                details=[{"field": "report_id", "issue": "Informe um UUID v4 válido."}],
            )
        query = select(Report).where(
            Report.id == report_id, Report.is_hidden.is_(False)
        )
        if lock:
            query = query.with_for_update()
        result = await self.session.scalar(
            query.execution_options(populate_existing=True, autoflush=False)
        )
        if result is None:
            raise EntityNotFoundException("Relato não encontrado.")


async def remove_author_references(session, user_id):
    await session.execute(
        delete(ReportInteraction).where(ReportInteraction.user_id == user_id)
    )
    await session.execute(
        update(Report)
        .where(Report.author_id == user_id)
        .values(author_id=None, is_anonymous=True)
    )
