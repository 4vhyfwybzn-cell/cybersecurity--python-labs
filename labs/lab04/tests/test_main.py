import json
from pathlib import Path
from unittest.mock import Mock

import pytest

from labs.lab04 import main

CVE_ID = "CVE-2099-10001"

SAMPLE_PATH = Path(__file__).resolve().parents[1] / "data" / "nvd_sample.json"


def test_offline_mode(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture,
) -> None:
    """Перевіряє локальний запуск без мережі."""
    fake_fetch = Mock(side_effect=AssertionError("Мережевий запит заборонено"))

    monkeypatch.setattr(
        main.api_client,
        "fetch_response",
        fake_fetch,
    )

    result = main.main(
        [
            "--cve",
            CVE_ID,
            "--input",
            str(SAMPLE_PATH),
        ]
    )

    captured = capsys.readouterr()
    report = json.loads(captured.out)

    assert result == 0
    assert report["variant"] == 5
    assert report["score"] == 9.8
    assert report["observed"] == "HIGH"
    assert report["decision"] == "review"
    assert captured.err == ""

    fake_fetch.assert_not_called()


def test_missing_file(
    tmp_path: Path,
    capsys: pytest.CaptureFixture,
) -> None:
    """Перевіряє відсутній файл."""
    result = main.main(
        [
            "--cve",
            CVE_ID,
            "--input",
            str(tmp_path / "missing.json"),
        ]
    )

    captured = capsys.readouterr()

    assert result == 1
    assert captured.out == ""
    assert "Не вдалося прочитати файл" in captured.err


def test_invalid_json(
    tmp_path: Path,
    capsys: pytest.CaptureFixture,
) -> None:
    """Перевіряє пошкоджений JSON-файл."""
    path = tmp_path / "invalid.json"
    path.write_text("invalid JSON", encoding="utf-8")

    result = main.main(
        [
            "--cve",
            CVE_ID,
            "--input",
            str(path),
        ]
    )

    captured = capsys.readouterr()

    assert result == 1
    assert captured.out == ""
    assert "Некоректний JSON" in captured.err


def test_invalid_cve() -> None:
    """Перевіряє неправильний формат CVE."""
    with pytest.raises(SystemExit) as error:
        main.main(["--cve", "INVALID"])

    assert error.value.code == 2


def test_invalid_variant(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture,
) -> None:
    """Перевіряє неправильний номер варіанта."""
    monkeypatch.setattr(main, "VARIANT_NUMBER", 99)

    result = main.main(["--cve", CVE_ID])
    captured = capsys.readouterr()

    assert result == 2
    assert "Некоректний номер варіанта" in captured.err
