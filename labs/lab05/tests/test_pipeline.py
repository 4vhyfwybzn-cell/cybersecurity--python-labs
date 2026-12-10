import pandas as pd
import pytest

from labs.lab05.analysis import (
    calculate_correlation,
    clean_data,
    group_summary,
    numpy_summary,
)
from labs.lab05.parsing import parse_page


def make_record(record_id, x="10", y="20"):
    return {
        "source_file": "test.html",
        "card_index": 1,
        "record_id": record_id,
        "observed_at": "2026-10-19",
        "group": "group-1",
        "x": x,
        "y": y,
    }


def test_parse_page():
    html = """
    <aside>
        <article class="measurement" data-id="IGNORE">
            <span class="y">999999</span>
        </article>
    </aside>

    <main id="measurements">
        <article class="measurement" data-id="TEST-001">
            <time datetime="2026-10-19"></time>
            <span class="group">group-1</span>
            <span class="x">10</span>
            <span class="y">25,50</span>
        </article>
    </main>
    """

    records = parse_page(html, "test.html")

    assert len(records) == 1
    assert records[0]["record_id"] == "TEST-001"
    assert records[0]["y"] == "25,50"
    assert records[0]["card_index"] == 1


def test_clean_data():
    raw = pd.DataFrame(
        [
            make_record("A", y="25,50"),
            make_record("B", y="—"),
            make_record("C", y=""),
            make_record("D", y="помилка"),
        ]
    )

    clean, rejected, quality = clean_data(raw)

    assert quality["raw_count"] == 4
    assert quality["clean_count"] == 3
    assert quality["rejected_count"] == 1
    assert quality["missing_y_count"] == 2

    assert clean.iloc[0]["y"] == 25.5
    assert rejected.iloc[0]["record_id"] == "D"


def test_duplicates():
    raw = pd.DataFrame(
        [
            make_record("A", y="помилка"),
            make_record("A", y="20"),
            make_record("A", y="90"),
        ]
    )

    clean, rejected, quality = clean_data(raw)

    assert len(clean) == 1
    assert len(rejected) == 1
    assert quality["duplicate_count"] == 1
    assert clean.iloc[0]["y"] == 20


def test_statistics():
    clean = pd.DataFrame(
        {
            "group": ["group-1"] * 3,
            "x": [1, 2, 3],
            "y": [10, None, 30],
        }
    )

    summary = group_summary(clean, 30)
    row = summary.iloc[0]

    assert row["rows"] == 3
    assert row["known_y"] == 2
    assert row["missing_y"] == 1
    assert row["mean_y"] == 20
    assert row["median_y"] == 20
    assert row["above_count"] == 1

    statistics = numpy_summary(clean)

    assert statistics["mean_y"] == 20
    assert statistics["std_y"] == 10

    correlation = calculate_correlation(clean)

    assert correlation["pairs"] == 2
    assert correlation["r"] is None
    assert correlation["status"] == "insufficient_data"


def test_negative_correlation():
    clean = pd.DataFrame(
        {
            "x": [1, 2, 3],
            "y": [3, 2, 1],
        }
    )

    result = calculate_correlation(clean)

    assert result["pairs"] == 3
    assert result["status"] == "ok"
    assert result["r"] == pytest.approx(-1.0)


def test_constant_correlation():
    clean = pd.DataFrame(
        {
            "x": [100, 100, 100],
            "y": [10, 20, 30],
        }
    )

    result = calculate_correlation(clean)

    assert result["pairs"] == 3
    assert result["r"] is None
    assert result["status"] == "constant_input"
