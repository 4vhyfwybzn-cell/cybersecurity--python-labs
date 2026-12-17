from unittest.mock import Mock

import pytest
import requests

from labs.lab04 import api_client

CVE_ID = "CVE-2099-10001"


def test_headers_without_key() -> None:
    """Перевіряє заголовки без API-ключа."""
    assert api_client.build_headers() == {
        "Accept": "application/json",
    }


def test_headers_with_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Перевіряє заголовки з тестовим ключем."""
    monkeypatch.setenv("NVD_API_KEY", "test-key-123")

    assert api_client.build_headers() == {
        "Accept": "application/json",
        "apiKey": "test-key-123",
    }


def test_successful_request(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Перевіряє успішний HTTP-запит."""
    payload = {"vulnerabilities": []}

    response = Mock(spec=requests.Response)
    response.status_code = 200
    response.json.return_value = payload

    fake_get = Mock(return_value=response)

    monkeypatch.setattr(
        api_client.requests,
        "get",
        fake_get,
    )

    result = api_client.fetch_response(CVE_ID)

    assert result == payload

    fake_get.assert_called_once_with(
        api_client.API_URL,
        params={"cveId": CVE_ID},
        headers={"Accept": "application/json"},
        timeout=(3.05, 10),
        allow_redirects=False,
    )

    response.raise_for_status.assert_called_once()


def test_timeout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Перевіряє перевищення часу очікування."""
    fake_get = Mock(
        side_effect=requests.exceptions.Timeout,
    )

    monkeypatch.setattr(
        api_client.requests,
        "get",
        fake_get,
    )

    with pytest.raises(ValueError, match="час очікування"):
        api_client.fetch_response(CVE_ID)


def test_connection_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Перевіряє помилку підключення."""
    fake_get = Mock(
        side_effect=requests.exceptions.ConnectionError,
    )

    monkeypatch.setattr(
        api_client.requests,
        "get",
        fake_get,
    )

    with pytest.raises(ValueError, match="підключення"):
        api_client.fetch_response(CVE_ID)


def test_http_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Перевіряє обробку HTTP-помилки."""
    response = Mock(spec=requests.Response)
    response.status_code = 429

    response.raise_for_status.side_effect = requests.exceptions.HTTPError(
        response=response
    )

    monkeypatch.setattr(
        api_client.requests,
        "get",
        Mock(return_value=response),
    )

    with pytest.raises(ValueError, match="429"):
        api_client.fetch_response(CVE_ID)


def test_invalid_json(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Перевіряє некоректну JSON-відповідь."""
    response = Mock(spec=requests.Response)
    response.status_code = 200

    response.json.side_effect = requests.exceptions.JSONDecodeError(
        "Invalid JSON", "", 0
    )

    monkeypatch.setattr(
        api_client.requests,
        "get",
        Mock(return_value=response),
    )

    with pytest.raises(ValueError, match="JSON"):
        api_client.fetch_response(CVE_ID)
