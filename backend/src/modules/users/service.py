"""Consultas de conta usadas pela autenticação."""

from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import UnauthorizedException
from src.core.security import (
    decrypt_sensitive_field,
    encrypt_sensitive_field,
)
from src.modules.users.public import (require_user as require_user, get_primary_emergency_phone as get_primary_emergency_phone)
from src.modules.users.models import EmergencyContact, User


async def get_user_profile(session: AsyncSession, user_id: UUID) -> dict:
    """Retorna username e e-mail descriptografado da conta autenticada."""
    user = await session.scalar(select(User).where(User.id == user_id))
    if user is None:
        raise UnauthorizedException()
    return {
        "id": user.id,
        "username": user.username,
        "email": decrypt_sensitive_field(user.email_encrypted),
    }


async def update_username(session: AsyncSession, user_id: UUID, new_username: str) -> str:
    """Atualiza o username da conta autenticada."""
    new_username = new_username.strip()
    if len(new_username) < 3 or len(new_username) > 50:
        from src.core.exceptions import BusinessRuleException
        raise BusinessRuleException("O apelido deve ter entre 3 e 50 caracteres.")
    user = await session.scalar(select(User).where(User.id == user_id))
    if user is None:
        raise UnauthorizedException()
    user.username = new_username
    await session.commit()
    return new_username


async def list_emergency_contacts(
    session: AsyncSession, user_id: UUID
) -> list[dict]:
    """Lista os contatos de emergência da conta autenticada."""
    await require_user(session, user_id)
    rows = (
        await session.scalars(
            select(EmergencyContact)
            .where(EmergencyContact.user_id == user_id)
            .order_by(EmergencyContact.is_primary.desc(), EmergencyContact.name.asc())
        )
    ).all()
    return [
        {
            "id": row.id,
            "name": row.name,
            "phone": decrypt_sensitive_field(row.phone_encrypted),
            "is_primary": row.is_primary,
        }
        for row in rows
    ]


async def replace_emergency_contacts(
    session: AsyncSession, user_id: UUID, contacts: list[dict]
) -> list[dict]:
    """Substitui os contatos de emergência da conta autenticada (até 3)."""
    await require_user(session, user_id)
    await session.execute(
        delete(EmergencyContact).where(EmergencyContact.user_id == user_id)
    )
    created: list[EmergencyContact] = []
    for item in contacts:
        contact = EmergencyContact(
            user_id=user_id,
            name=item["name"].strip(),
            phone_encrypted=encrypt_sensitive_field(item["phone"]),
            is_primary=bool(item["is_primary"]),
        )
        session.add(contact)
        created.append(contact)
    await session.commit()
    return [
        {
            "id": contact.id,
            "name": contact.name,
            "phone": decrypt_sensitive_field(contact.phone_encrypted),
            "is_primary": contact.is_primary,
        }
        for contact in created
    ]
