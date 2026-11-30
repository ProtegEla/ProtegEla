"""Mutações públicas de comentários na transação do chamador."""

from sqlalchemy import delete, update
from src.modules.comments.models import Comment


async def delete_for_report(session, report_id):
    await session.execute(delete(Comment).where(Comment.report_id == report_id))


async def anonymize_author(session, user_id):
    await session.execute(
        update(Comment)
        .where(Comment.author_id == user_id)
        .values(is_deleted=True, text=None, author_id=None)
    )
