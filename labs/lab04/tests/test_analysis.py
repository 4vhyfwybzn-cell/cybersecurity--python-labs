import json
from pathlib import Path

import pytest

from labs.lab04.analysis import build_report, extract_record

CVE_ID = "CVE-2099-10001"
VARIANT = 5

SAMPLE_PATH = Path(__file__).resolve().parents[1] / "data" / "nvd_sample.json"


@pytest.fixture
def payload() -> dict:
    """Завантажує нову копію тестових даних."""
    return json.loads(SAMPLE_PATH.read_text(encoding="utf-8"))


def get_metrics(payload: dict) -> list:
    """Повертає список оцінок CVSS."""
    return payload["vulnerabilities"][0]["cve"]["metrics"]["cvssMetricV31"]


@pytest.mark.parametrize(
    ("score", "impact", "expected"),
    [
        (6.9, "HIGH", "other"),
        (7.0, "HIGH", "review"),
        (7.1, "HIGH", "review"),
        (9.8, "LOW", "other"),
        (9.8, "NONE", "other"),
    ],
)
def test_variant_rule(
    payload: dict,
    score: float,
    impact: str,
    expected: str,
) -> None:
    """Перевіряє поріг та ознаку варіанта."""
    data = get_metrics(payload)[0]["cvssData"]

    data["baseScore"] = score
    data["confidentialityImpact"] = impact

    record = extract_record(payload, CVE_ID)
    report = build_report(record, CVE_ID, VARIANT)

    assert report["decision"] == expected
    assert report["score"] == score
    assert report["observed"] == impact


def test_not_found() -> None:
    """Перевіряє відсутність запису."""
    record = extract_record(
        {"vulnerabilities": []},
        CVE_ID,
    )

    report = build_report(record, CVE_ID, VARIANT)

    assert report["decision"] == "not_found"
    assert report["score"] is None


def test_rejected(payload: dict) -> None:
    """Перевіряє відхилений запис."""
    cve = payload["vulnerabilities"][0]["cve"]
    cve["vulnStatus"] = "Rejected"

    record = extract_record(payload, CVE_ID)
    report = build_report(record, CVE_ID, VARIANT)

    assert report["decision"] == "rejected"
    assert report["score"] is None


def test_missing_score(payload: dict) -> None:
    """Перевіряє відсутність оцінки CVSS."""
    get_metrics(payload).clear()

    record = extract_record(payload, CVE_ID)
    report = build_report(record, CVE_ID, VARIANT)

    assert report["decision"] == "insufficient_data"
    assert report["score"] is None


def test_missing_field(payload: dict) -> None:
    """Перевіряє відсутність потрібної метрики."""
    data = get_metrics(payload)[0]["cvssData"]
    del data["confidentialityImpact"]

    record = extract_record(payload, CVE_ID)
    report = build_report(record, CVE_ID, VARIANT)

    assert report["decision"] == "insufficient_data"
    assert report["observed"] is None


@pytest.mark.parametrize("invalid", [None, 123, "INVALID"])
def test_invalid_field(payload: dict, invalid: object) -> None:
    """Перевіряє некоректні значення метрики."""
    data = get_metrics(payload)[0]["cvssData"]
    data["confidentialityImpact"] = invalid

    record = extract_record(payload, CVE_ID)

    with pytest.raises(ValueError, match="confidentialityImpact"):
        build_report(record, CVE_ID, VARIANT)


def test_primary_priority(payload: dict) -> None:
    """Перевіряє пріоритет оцінки Primary."""
    metrics = get_metrics(payload)

    secondary = {
        "type": "Secondary",
        "cvssData": {
            "baseScore": 4.0,
            "confidentialityImpact": "LOW",
        },
    }

    metrics.insert(0, secondary)

    record = extract_record(payload, CVE_ID)
    report = build_report(record, CVE_ID, VARIANT)

    assert report["score"] == 9.8
    assert report["decision"] == "review"


def test_first_without_primary(payload: dict) -> None:
    """Перевіряє вибір першої оцінки без Primary."""
    metrics = get_metrics(payload)
    metrics[0]["type"] = "Secondary"

    metrics.insert(
        0,
        {
            "type": "Secondary",
            "cvssData": {
                "baseScore": 4.0,
                "confidentialityImpact": "LOW",
            },
        },
    )

    record = extract_record(payload, CVE_ID)
    report = build_report(record, CVE_ID, VARIANT)

    assert report["score"] == 4.0
    assert report["decision"] == "other"
