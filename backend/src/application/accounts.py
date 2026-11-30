"""Exclusão de conta em uma única transação; colaboradores não fazem commit."""

from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from src.modules.users.public import verify_account_password, delete_account
from src.modules.comments.public import anonymize_author
from src.modules.reports.public import remove_author_references


async def delete_user_account(
    session: AsyncSession, user_id: UUID, password: str
) -> None:
    await verify_account_password(session, user_id, password)
    await anonymize_author(session, user_id)
    await remove_author_references(session, user_id)
    await delete_account(session, user_id)
    await session.commit()
