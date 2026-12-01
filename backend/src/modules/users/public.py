"""Operações públicas de contas; ORM permanece sob propriedade de users.

Operações sem commit participam da transação do chamador.
"""

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import UnauthorizedException
from src.core.security import encrypt_sensitive_field, decrypt_sensitive_field
from src.modules.users.models import User, EmergencyContact


@dataclass(frozen=True)
class Account:
    id: UUID
    username: str | None = None
    password_hash: str | None = None


async def require_user(session: AsyncSession, user_id: UUID, *, lock=False) -> None:
    query = select(User.id).where(User.id == user_id)
    if lock:
        query = query.with_for_update()
    if await session.scalar(query) is None:
        raise UnauthorizedException()


async def find_credentials(session: AsyncSession, email_lookup: str) -> Account | None:
    user = await session.scalar(select(User).where(User.email_lookup == email_lookup))
    return None if user is None else Account(user.id, password_hash=user.password_hash)


async def email_exists(session: AsyncSession, email_lookup: str) -> bool:
    return (
        await session.scalar(select(User.id).where(User.email_lookup == email_lookup))
        is not None
    )


async def register_account(
    session, *, username, email, email_lookup, password_hash, contacts
):
    user = User(
        username=username,
        email_encrypted=encrypt_sensitive_field(email),
        email_lookup=email_lookup,
        password_hash=password_hash,
    )
    for contact in contacts:
        user.emergency_contacts.append(
            EmergencyContact(
                name=contact["name"],
                phone_encrypted=encrypt_sensitive_field(contact["phone"]),
                is_primary=contact["is_primary"],
            )
        )
    session.add(user)
    await session.commit()
    return Account(user.id, user.username)


async def set_password(session, user_id, password_hash):
    user = await session.get(User, user_id)
    if user is None:
        raise UnauthorizedException("Token inválido ou expirado.")
    user.password_hash = password_hash


async def change_password(session, user_id, current_password, new_password):
    from src.core.security import (
        verify_password,
        validate_password_strength,
        hash_password,
    )

    user = await session.scalar(select(User).where(User.id == user_id))
    if user is None or not verify_password(current_password, user.password_hash):
        raise UnauthorizedException("Senha atual incorreta.")
    validate_password_strength(new_password)
    user.password_hash = hash_password(new_password)


async def verify_account_password(session, user_id, password):
    from src.core.security import verify_password

    user = await session.scalar(select(User).where(User.id == user_id))
    if user is None:
        raise UnauthorizedException()
    if not verify_password(password, user.password_hash):
        raise UnauthorizedException("Senha atual incorreta.")


async def delete_account(session, user_id):
    await session.execute(delete(User).where(User.id == user_id))


def author_directory():
    """Projeção SQL pública somente de leitura para joins de apresentação."""
    return select(User.id, User.username).subquery("authors")


async def get_primary_emergency_phone(
    session: AsyncSession, user_id: UUID
) -> str | None:
    """Retorna o telefone principal da conta, quando cadastrado."""
    encrypted_phone = await session.scalar(
        select(EmergencyContact.phone_encrypted).where(
            EmergencyContact.user_id == user_id,
            EmergencyContact.is_primary.is_(True),
        )
    )
    if encrypted_phone is None:
        return None
    return decrypt_sensitive_field(encrypted_phone)
