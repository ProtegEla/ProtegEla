"""CSV normalizado SSP: qualidade, versões e privacidade."""

import csv
import io
from shapely.geometry import Point, Polygon, box
import pytest
from src.modules.risk_zones.service import HEADERS, parse_csv

BOUNDARY = box(-46.8, -23.8, -46.4, -23.3)


def row(**changes):
    return {
        "NOME_DELEGACIA": "Delegacia teste",
        "ANO_BO": "2026",
        "NUM_BO": "TESTE",
        "VERSAO": "1",
        "RUBRICA": "Furto (art. 155)",
        "CIDADE": "São Paulo",
        "DATA_OCORRENCIA_BO": "2026-01-01",
        "LATITUDE": "-23.55",
        "LONGITUDE": "-46.63",
        "LOGRADOURO": "",
        **changes,
    }


def content(*rows):
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=sorted(HEADERS))
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode()


def test_dedup_latest_version_and_normalization():
    candidates, counts = parse_csv(
        content(row(), row(), row(VERSAO="2", LATITUDE="-23.56")), BOUNDARY
    )
    assert len(candidates) == 1
    candidate = next(iter(candidates.values()))
    assert candidate.version == 2 and candidate.latitude == -23.56
    assert counts == {"rows": 3, "accepted": 1}


@pytest.mark.parametrize(
    "changes,reason",
    [
        ({"LATITUDE": ""}, "invalid_date_or_location"),
        ({"LATITUDE": "NaN"}, "invalid_location"),
        ({"LONGITUDE": "0"}, "invalid_location"),
        ({"LATITUDE": "91"}, "invalid_location"),
        ({"DATA_OCORRENCIA_BO": "01/01/2026"}, "invalid_date_or_location"),
        ({"LONGITUDE": "-47"}, "outside_boundary"),
        ({"CIDADE": "Santos"}, "outside_city"),
        (
            {"LOGRADOURO": "VEDAÇÃO DA DIVULGAÇÃO DOS DADOS RELATIVOS"},
            "protected_location",
        ),
        ({"RUBRICA": "tráfico drogas (Art.33, caput)"}, "unsupported_nature"),
        (
            {"RUBRICA": "Lesão corporal culposa na direção de veículo automotor (Art. 303)"},
            "unsupported_nature",
        ),
    ],
)
def test_rejected_rows(changes, reason):
    candidates, counts = parse_csv(content(row(**changes)), BOUNDARY)
    item = next(iter(candidates.values()))
    assert item.rejection == reason
    assert counts[reason] == 1


@pytest.mark.parametrize(
    ("rubrica", "expected_category"),
    [
        ("Furto (art. 155)", "Furto"),
        ("Roubo (art. 157)", "Roubo"),
        ("Lesão corporal (art. 129)", "Violência"),
        ("Feminicídio", "Violência"),
    ],
)
def test_accepted_street_crime_categories(rubrica, expected_category):
    candidates, counts = parse_csv(content(row(RUBRICA=rubrica)), BOUNDARY)
    item = next(iter(candidates.values()))
    assert item.rejection is None
    assert item.category == expected_category
    assert counts["accepted"] == 1


def test_latest_conflict_not_arbitrarily_selected():
    candidates, _ = parse_csv(content(row(), row(LATITUDE="-23.56")), BOUNDARY)
    assert next(iter(candidates.values())).rejection == "conflicting_latest_version"


def test_nature_changes_in_latest_version():
    candidates, _ = parse_csv(
        content(row(), row(VERSAO="2", RUBRICA="Perda/Extravio")), BOUNDARY
    )
    assert next(iter(candidates.values())).rejection == "unsupported_nature"


@pytest.mark.parametrize("changes", [{"VERSAO": ""}, {"NUM_BO": ""}, {"VERSAO": "0"}])
def test_invalid_identity_cancels_load(changes):
    with pytest.raises(ValueError):
        parse_csv(content(row(**changes)), BOUNDARY)


def test_missing_headers():
    with pytest.raises(ValueError):
        parse_csv(b"LATITUDE,LONGITUDE\n-23,-46", BOUNDARY)


@pytest.mark.parametrize(
    "boundary,message",
    [
        (Point(-46.63, -23.55), "Polygon/MultiPolygon válido"),
        (Polygon(), "Polygon/MultiPolygon válido"),
        (Polygon([(0, 0), (1, 1), (1, 0), (0, 1), (0, 0)]), "Polygon/MultiPolygon válido"),
        (box(-181, -24, -46, -23), "fora de WGS84"),
    ],
)
def test_invalid_boundary_precedes_csv_validation(boundary, message):
    with pytest.raises(ValueError, match=message):
        parse_csv(b"invalid headers", boundary)


@pytest.mark.parametrize("malformation", ["duplicate_header", "incomplete", "extra"])
def test_malformed_csv_is_rejected(malformation):
    lines = content(row()).decode().splitlines()
    if malformation == "duplicate_header":
        lines[0] += ",VERSAO"
        lines[1] += ",1"
        message = "Cabeçalhos SSP obrigatórios ausentes ou duplicados."
    elif malformation == "incomplete":
        lines[1] = lines[1].rsplit(",", 1)[0]
        message = "CSV com linha incompleta ou colunas excedentes."
    else:
        lines[1] += ",extra"
        message = "CSV com linha incompleta ou colunas excedentes."
    with pytest.raises(ValueError) as error:
        parse_csv("\n".join(lines).encode(), BOUNDARY)
    assert str(error.value) == message


@pytest.mark.parametrize(
    "changes,reason",
    [
        ({"LATITUDE": "bad", "CIDADE": "Santos"}, "outside_city"),
        (
            {"LATITUDE": "bad", "CIDADE": "Santos", "LOGRADOURO": "VEDAÇÃO DA DIVULGAÇÃO"},
            "protected_location",
        ),
        (
            {"LOGRADOURO": "VEDAÇÃO DA DIVULGAÇÃO", "RUBRICA": "Perda/Extravio"},
            "unsupported_nature",
        ),
    ],
)
def test_rejection_precedence_does_not_expose_location(changes, reason):
    candidates, counts = parse_csv(content(row(**changes)), BOUNDARY)
    candidate = next(iter(candidates.values()))
    assert candidate.rejection == reason
    assert candidate.latitude is candidate.longitude is candidate.incident_date is None
    assert counts == {"rows": 1, reason: 1}


def test_conflict_precedes_unsupported_nature():
    candidates, counts = parse_csv(
        content(row(RUBRICA="Perda/Extravio"), row(RUBRICA="Perda/Extravio", LATITUDE="-23.56")),
        BOUNDARY,
    )
    candidate = next(iter(candidates.values()))
    assert candidate.rejection == "conflicting_latest_version"
    assert candidate.latitude is candidate.longitude is candidate.incident_date is None
    assert counts == {"rows": 2, "conflicting_latest_version": 1}
