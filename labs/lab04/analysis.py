"""Перевірка та аналіз даних про вразливості."""

import math

RULES = {
    1: (7.0, "attackVector", "NETWORK"),
    2: (8.0, "attackComplexity", "LOW"),
    3: (7.0, "privilegesRequired", "NONE"),
    4: (8.0, "userInteraction", "NONE"),
    5: (7.0, "confidentialityImpact", "HIGH"),
    6: (7.0, "integrityImpact", "HIGH"),
    7: (7.0, "availabilityImpact", "HIGH"),
    8: (9.0, "scope", "CHANGED"),
    9: (5.0, "attackVector", "LOCAL"),
    10: (6.0, "privilegesRequired", "LOW"),
    11: (6.0, "userInteraction", "REQUIRED"),
    12: (6.0, "confidentialityImpact", "LOW"),
    13: (6.0, "integrityImpact", "LOW"),
    14: (6.0, "availabilityImpact", "LOW"),
    15: (8.0, "attackComplexity", "HIGH"),
}

ALLOWED_VALUES = {
    "attackVector": ("NETWORK", "ADJACENT_NETWORK", "LOCAL", "PHYSICAL"),
    "attackComplexity": ("LOW", "HIGH"),
    "privilegesRequired": ("NONE", "LOW", "HIGH"),
    "userInteraction": ("NONE", "REQUIRED"),
    "scope": ("UNCHANGED", "CHANGED"),
    "confidentialityImpact": ("NONE", "LOW", "HIGH"),
    "integrityImpact": ("NONE", "LOW", "HIGH"),
    "availabilityImpact": ("NONE", "LOW", "HIGH"),
}


def validate_type(
    value: object,
    expected_type: type,
    message: str,
) -> None:
    """Перевіряє відповідність типу даних контракту NVD."""
    if isinstance(value, expected_type):
        return

    raise ValueError(message)


def optional_string(data: dict, key: str) -> str | None:
    """Перевіряє необов'язкове текстове поле."""
    if key not in data:
        return None

    value = data[key]

    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Некоректне поле {key}")

    return value


def extract_record(payload: object, cve_id: str) -> dict | None:
    """Повертає статус, опис, оцінку, джерело та дані CVSS."""
    validate_type(payload, dict, "Відповідь повинна бути словником")

    vulnerabilities = payload.get("vulnerabilities")

    validate_type(vulnerabilities, list, "Некоректний список vulnerabilities")

    if not vulnerabilities:
        return None

    if len(vulnerabilities) != 1:
        raise ValueError("Очікується один запис CVE")

    item = vulnerabilities[0]

    validate_type(item, dict, "Некоректний запис вразливості")

    cve = item.get("cve")

    validate_type(cve, dict, "Відсутній об'єкт cve")

    if cve.get("id") != cve_id:
        raise ValueError("Ідентифікатор CVE не збігається")

    status = optional_string(cve, "vulnStatus")

    descriptions = cve.get("descriptions", [])

    validate_type(descriptions, list, "Некоректний список descriptions")

    description = None

    for entry in descriptions:
        validate_type(entry, dict, "Некоректний опис")

        lang = entry.get("lang")
        value = entry.get("value")

        validate_type(lang, str, "Некоректне поле lang")
        validate_type(value, str, "Некоректне поле value")

        if lang == "en" and value.strip() and description is None:
            description = value

    record = {
        "description": description,
        "vuln_status": status,
        "cvss_version": None,
        "score": None,
        "score_source": None,
        "vector": None,
        "cvss_data": {},
    }

    # Відхилені записи та записи без статусу не аналізуємо.
    if status is None or status == "Rejected":
        return record

    metrics = cve.get("metrics", {})

    validate_type(metrics, dict, "Некоректне поле metrics")

    scores = metrics.get("cvssMetricV31", [])

    validate_type(scores, list, "Некоректне поле cvssMetricV31")

    if not scores:
        return record

    if any(not isinstance(entry, dict) for entry in scores):
        raise ValueError("Некоректна структура оцінок CVSS")

    # Вибираємо першу Primary або першу доступну оцінку.
    selected = next(
        (entry for entry in scores if entry.get("type") == "Primary"),
        scores[0],
    )

    cvss_data = selected.get("cvssData")

    validate_type(cvss_data, dict, "Некоректне поле cvssData")

    score = cvss_data.get("baseScore")

    if (
        isinstance(score, bool)
        or not isinstance(score, (int, float))
        or not 0 <= score <= 10
        or not math.isfinite(score)
    ):
        raise ValueError("Некоректна оцінка CVSS")

    version = optional_string(cvss_data, "version")

    if version is not None and version != "3.1":
        raise ValueError("Очікується версія CVSS 3.1")

    record.update(
        {
            "cvss_version": version,
            "score": score,
            "score_source": optional_string(selected, "source"),
            "vector": optional_string(cvss_data, "vectorString"),
            "cvss_data": cvss_data.copy(),
        }
    )

    return record


def build_report(
    record: dict | None,
    cve_id: str,
    variant: int,
) -> dict:
    """Застосовує правило варіанта та формує звіт."""
    if (
        isinstance(variant, bool)
        or not isinstance(variant, int)
        or variant not in RULES
    ):
        raise ValueError("Некоректний номер варіанта")

    threshold, field, expected = RULES[variant]

    report = {
        "cve_id": cve_id,
        "variant": variant,
        "description": None,
        "vuln_status": None,
        "cvss_version": None,
        "score": None,
        "score_source": None,
        "vector": None,
        "rule": {
            "threshold": threshold,
            "field": field,
            "expected": expected,
        },
        "observed": None,
        "decision": "not_found",
    }

    if record is None:
        return report

    for key in (
        "description",
        "vuln_status",
        "cvss_version",
        "score",
        "score_source",
        "vector",
    ):
        report[key] = record[key]

    if record["vuln_status"] == "Rejected":
        report["decision"] = "rejected"
        return report

    if record["vuln_status"] is None or record["score"] is None:
        report["decision"] = "insufficient_data"
        return report

    cvss_data = record["cvss_data"]

    if field not in cvss_data:
        report["decision"] = "insufficient_data"
        return report

    observed = cvss_data[field]

    if not isinstance(observed, str) or observed not in ALLOWED_VALUES[field]:
        raise ValueError(f"Некоректне значення {field}")

    report["observed"] = observed

    if record["score"] >= threshold and observed == expected:
        report["decision"] = "review"
    else:
        report["decision"] = "other"

    return report
