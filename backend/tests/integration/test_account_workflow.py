"""Atomicidade da orquestração pública entre users, reports e comments."""

from datetime import date
from uuid import uuid4

import pytest
from geoalchemy2.shape import from_shape
from shapely.geometry import Point
from sqlalchemy import func, select

from conftest import new_user
from src.application import accounts
from src.core.security import hash_password
from src.modules.comments.models import Comment
from src.modules.reports.models import Report, ReportInteraction, ReportInteractionKind
from src.modules.users.models import User


@pytest.mark.anyio
@pytest.mark.parametrize("fail_cleanup", [False, True])
async def test_delete_account_is_atomic_across_public_operations(
    test_db, monkeypatch, fail_cleanup
):
    owner = new_user()
    owner.password_hash = hash_password("Senha@123")
    report = Report(
        id=uuid4(),
        author_id=owner.id,
        category="Furto",
        location=from_shape(Point(-46.63, -23.55), srid=4326),
        incident_date=date(2000, 1, 1),
        incident_period="noite",
        is_anonymous=False,
    )
    comment = Comment(
        id=uuid4(), report_id=report.id, author_id=owner.id, text="Preservar"
    )
    async with test_db() as session:
        session.add(owner)
        await session.flush()
        session.add(report)
        await session.flush()
        session.add_all(
            [
                comment,
                ReportInteraction(
                    report_id=report.id,
                    user_id=owner.id,
                    kind=ReportInteractionKind.CONFIRMATION,
                ),
            ]
        )
        await session.commit()

    original = accounts.remove_author_references

    async def fail_after_cleanup(session, user_id):
        await original(session, user_id)
        raise RuntimeError("falha simulada após limpeza")

    if fail_cleanup:
        monkeypatch.setattr(accounts, "remove_author_references", fail_after_cleanup)
    async with test_db() as session:
        if fail_cleanup:
            with pytest.raises(RuntimeError, match="falha simulada"):
                await accounts.delete_user_account(session, owner.id, "Senha@123")
            await session.rollback()
        else:
            await accounts.delete_user_account(session, owner.id, "Senha@123")

    async with test_db() as session:
        saved_report = await session.get(Report, report.id)
        saved_comment = await session.get(Comment, comment.id)
        assert (await session.get(User, owner.id) is not None) == fail_cleanup
        assert saved_report.author_id == (owner.id if fail_cleanup else None)
        assert saved_comment.text == ("Preservar" if fail_cleanup else None)
        assert saved_comment.author_id == (owner.id if fail_cleanup else None)
        assert await session.scalar(
            select(func.count()).select_from(ReportInteraction)
        ) == (1 if fail_cleanup else 0)
