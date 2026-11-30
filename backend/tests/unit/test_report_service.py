from dataclasses import asdict, replace
from datetime import UTC, date, datetime, time
from unittest.mock import AsyncMock, Mock
from uuid import uuid1, uuid4
from zoneinfo import ZoneInfo

import pytest
from geoalchemy2.shape import from_shape, to_shape
from shapely.geometry import Point
from sqlalchemy.ext.asyncio import AsyncSession
from src.core.exceptions import (
    AppException,
    BusinessRuleException,
    EntityNotFoundException,
)
from src.modules.reports.models import IncidentPeriod, ReportCategory
from src.modules.reports.service import CreateReportData, ReportService


@pytest.fixture
def data() -> CreateReportData:
    return CreateReportData(
        latitude=-23.55052,
        longitude=-46.633308,
        category=ReportCategory.ASSEDIO,
        incident_date=date(2026, 10, 25),
        incident_period=IncidentPeriod.NOITE,
        is_anonymous=True,
    )


@pytest.fixture
def session() -> Mock:
    session = Mock(spec=AsyncSession)
    session.scalar = AsyncMock(return_value=0)
    return session


@pytest.mark.anyio
async def test_create_normalizes_text_and_preserves_author(
    session: Mock, data: CreateReportData
) -> None:
    author_id, device_id = uuid4(), uuid4()
    service = ReportService(session, today=lambda: date(2026, 10, 26))
    report = await service.create(
        replace(data, description="  relato  ", address_reference="  "),
        author_id=author_id,
        device_id=device_id,
    )
    assert report.author_id == author_id
    assert report.device_id == device_id
    assert report.is_anonymous is True
    assert report.description == "relato"
    assert report.address_reference is None
    assert report.incident_time is None
    point = to_shape(report.location)
    assert (point.x, point.y) == (data.longitude, data.latitude)
    session.commit.assert_awaited_once()
    session.rollback.assert_not_awaited()


@pytest.mark.anyio
@pytest.mark.parametrize("operation", ["create", "edit"])
@pytest.mark.parametrize(
    "changes, field",
    [
        ({"latitude": float("nan")}, "location.latitude"),
        ({"latitude": 91}, "location.latitude"),
        ({"latitude": 10**1000}, "location.latitude"),
        ({"longitude": float("inf")}, "location.longitude"),
        ({"longitude": -181}, "location.longitude"),
        ({"latitude": True}, "location.latitude"),
        ({"category": "outra"}, "category"),
        ({"incident_period": "outro"}, "incident_period"),
        ({"description": "x" * 1001}, "description"),
        ({"address_reference": "x" * 256}, "location.address_reference"),
        ({"incident_date": date(2026, 10, 27)}, "incident_date"),
        ({"incident_time": time(12)}, "incident_time"),
        ({"incident_time": time(20, 0, 1)}, "incident_time"),
        ({"incident_time": time(20, tzinfo=UTC)}, "incident_time"),
        ({"is_anonymous": "true"}, "is_anonymous"),
    ],
)
async def test_invalid_data_never_reaches_persistence(
    session: Mock, data: CreateReportData, changes: dict, field: str, operation: str
) -> None:
    service = ReportService(session, today=lambda: date(2026, 10, 26))
    with pytest.raises(BusinessRuleException) as error:
        if operation == "create":
            await service.create(
                replace(data, **changes), author_id=uuid4(), device_id=uuid4()
            )
        else:
            await service.edit(uuid4(), replace(data, **changes), author_id=uuid4())
    assert error.value.code == "VALIDATION_ERROR"
    assert error.value.details[0]["field"] == field
    session.execute.assert_not_called()
    session.add.assert_not_called()
    session.scalar.assert_not_called()
    session.rollback.assert_not_awaited()


@pytest.mark.anyio
@pytest.mark.parametrize(
    "description,reference",
    [("  relato  ", "  praça  "), (" \n ", "  "), (" " + "x" * 1000, "x" * 255)],
)
async def test_create_and_edit_prepare_same_fields_without_changing_identity(
    session, data, description, reference
):
    author_id, device_id = uuid4(), uuid4()
    service = ReportService(session, today=lambda: date(2026, 10, 26))
    changed = replace(
        data, description=description, address_reference=reference,
        category="Furto", incident_period="tarde", incident_time=time(12),
        is_anonymous=False,
    )
    created = await service.create(changed, author_id=author_id, device_id=device_id)
    report = await service.create(data, author_id=author_id, device_id=device_id)
    report.id = uuid4()
    original_created = report.created_at
    session.scalar.return_value = report

    edited = await service.edit(report.id, changed, author_id=author_id)

    for field in (
        "category", "description", "address_reference", "incident_date",
        "incident_period", "incident_time", "is_anonymous",
    ):
        assert getattr(edited, field) == getattr(created, field)
    assert to_shape(edited.location).equals(to_shape(created.location))
    assert edited.location.srid == 4326
    assert edited.author_id == author_id
    assert edited.device_id == device_id
    assert edited.id == report.id
    assert edited.created_at is original_created
    assert changed.description == description
    assert changed.address_reference == reference


@pytest.mark.anyio
@pytest.mark.parametrize("operation", ["create", "edit"])
@pytest.mark.parametrize(
    "changes,field",
    [
        ({"latitude": True, "category": "outra"}, "location.latitude"),
        ({"incident_date": date(2026, 10, 27), "incident_time": time(12)}, "incident_date"),
        ({"is_anonymous": "true", "incident_time": time(12)}, "is_anonymous"),
        ({"description": "x" * 1001, "address_reference": "x" * 256}, "description"),
    ],
)
async def test_validation_preserves_first_error(session, data, operation, changes, field):
    service = ReportService(session, today=lambda: date(2026, 10, 26))
    with pytest.raises(BusinessRuleException) as error:
        if operation == "create":
            await service.create(replace(data, **changes), author_id=uuid4(), device_id=uuid4())
        else:
            await service.edit(uuid4(), replace(data, **changes), author_id=uuid4())
    assert error.value.details[0]["field"] == field
    session.scalar.assert_not_called()


@pytest.mark.anyio
@pytest.mark.parametrize("operation", ["scalar", "flush", "refresh", "commit"])
async def test_edit_persistence_failure_rolls_back(session, data, operation):
    author_id = uuid4()
    session.scalar.return_value = Mock(author_id=author_id)
    getattr(session, operation).side_effect = RuntimeError("database failure")
    with pytest.raises(RuntimeError, match="database failure"):
        await ReportService(session).edit(uuid4(), data, author_id=author_id)
    session.rollback.assert_awaited_once()


@pytest.mark.anyio
@pytest.mark.parametrize(
    "period, hour, minute",
    [
        (IncidentPeriod.MADRUGADA, 0, 0),
        (IncidentPeriod.MADRUGADA, 5, 59),
        (IncidentPeriod.MANHA, 6, 0),
        (IncidentPeriod.MANHA, 11, 59),
        (IncidentPeriod.TARDE, 12, 0),
        (IncidentPeriod.TARDE, 17, 59),
        (IncidentPeriod.NOITE, 18, 0),
        (IncidentPeriod.NOITE, 23, 59),
    ],
)
async def test_period_boundaries(
    session: Mock,
    data: CreateReportData,
    period: IncidentPeriod,
    hour: int,
    minute: int,
) -> None:
    service = ReportService(session, today=lambda: date(2026, 10, 26))
    report = await service.create(
        replace(data, incident_period=period, incident_time=time(hour, minute)),
        author_id=uuid4(),
        device_id=uuid4(),
    )
    assert report.incident_time == time(hour, minute)


@pytest.mark.anyio
async def test_text_limits_apply_after_trimming(
    session: Mock, data: CreateReportData
) -> None:
    service = ReportService(session, today=lambda: date(2026, 10, 26))
    report = await service.create(
        replace(data, description=" " + "x" * 1000 + " ", address_reference="x" * 255),
        author_id=uuid4(),
        device_id=uuid4(),
    )
    assert len(report.description) == 1000
    assert len(report.address_reference) == 255


@pytest.mark.anyio
async def test_future_date_uses_sao_paulo_calendar(
    session: Mock, data: CreateReportData
) -> None:
    instant = datetime(2026, 10, 26, 1, tzinfo=UTC)
    service = ReportService(
        session, today=lambda: instant.astimezone(ZoneInfo("America/Sao_Paulo")).date()
    )
    with pytest.raises(BusinessRuleException):
        await service.create(
            replace(data, incident_date=date(2026, 10, 26)),
            author_id=uuid4(),
            device_id=uuid4(),
        )


@pytest.mark.anyio
async def test_rate_limit_rolls_back_without_inserting(
    session: Mock, data: CreateReportData
) -> None:
    session.scalar.return_value = 5
    service = ReportService(session, today=lambda: date(2026, 10, 26))
    with pytest.raises(AppException) as error:
        await service.create(data, author_id=uuid4(), device_id=uuid4())
    assert error.value.code == "RATE_LIMIT_EXCEEDED"
    assert error.value.status_code == 429
    session.add.assert_not_called()
    session.commit.assert_not_awaited()
    session.rollback.assert_awaited_once()


@pytest.mark.anyio
@pytest.mark.parametrize("operation", ["execute", "flush", "refresh", "commit"])
async def test_persistence_failure_rolls_back(
    session: Mock, data: CreateReportData, operation: str
) -> None:
    getattr(session, operation).side_effect = RuntimeError("database failure")
    service = ReportService(session, today=lambda: date(2026, 10, 26))
    with pytest.raises(RuntimeError, match="database failure"):
        await service.create(data, author_id=uuid4(), device_id=uuid4())
    session.rollback.assert_awaited_once()


@pytest.mark.anyio
@pytest.mark.parametrize("anonymous", [True, False])
async def test_details_only_return_public_data(session: Mock, anonymous: bool) -> None:
    row = {
        "id": uuid4(),
        "location": from_shape(Point(-46.633308, -23.55052), srid=4326),
        "address_reference": None,
        "category": ReportCategory.ASSEDIO,
        "description": None,
        "incident_date": date(2000, 1, 1),
        "incident_period": IncidentPeriod.NOITE,
        "incident_time": None,
        "is_anonymous": anonymous,
        "created_at": datetime(2026, 10, 26, 17, tzinfo=UTC),
        "confirmations_count": 0,
    }
    result = Mock()
    result.mappings.return_value.one_or_none.return_value = row
    session.execute.return_value = result

    details = await ReportService(session).get_details(row["id"])

    assert set(asdict(details)) == {
        "id",
        "latitude",
        "longitude",
        "address_reference",
        "category",
        "description",
        "incident_date",
        "incident_period",
        "incident_time",
        "is_anonymous",
        "created_at",
        "confirmations_count",
    }
    assert details.id == row["id"]
    assert details.latitude == -23.55052
    assert details.longitude == -46.633308
    assert details.is_anonymous is anonymous
    assert details.incident_time is None
    assert details.description is None
    assert details.address_reference is None
    assert details.confirmations_count == 0
    assert details.created_at == row["created_at"]
    session.execute.assert_awaited_once()
    session.add.assert_not_called()
    session.commit.assert_not_awaited()
    session.rollback.assert_not_awaited()


@pytest.mark.anyio
async def test_details_return_not_found_without_writing(session: Mock) -> None:
    result = Mock()
    result.mappings.return_value.one_or_none.return_value = None
    session.execute.return_value = result
    with pytest.raises(EntityNotFoundException) as error:
        await ReportService(session).get_details(uuid4())
    assert error.value.code == "NOT_FOUND"
    assert error.value.status_code == 404
    session.add.assert_not_called()
    session.commit.assert_not_awaited()


@pytest.mark.anyio
@pytest.mark.parametrize("report_id", ["invalid", None, uuid1()])
async def test_details_reject_invalid_uuid_without_querying(
    session: Mock, report_id: object
) -> None:
    with pytest.raises(BusinessRuleException) as error:
        await ReportService(session).get_details(report_id)
    assert error.value.details[0]["field"] == "report_id"
    session.execute.assert_not_called()
