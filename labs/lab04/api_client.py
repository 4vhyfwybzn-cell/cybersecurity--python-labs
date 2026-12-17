import os

import requests

API_URL = "https://services.nvd.nist.gov/rest/json/cves/2.0"


def build_headers() -> dict[str, str]:
    """Формує заголовки HTTP-запиту."""
    headers = {"Accept": "application/json"}

    api_key = os.getenv("NVD_API_KEY", "").strip()

    if api_key:
        headers["apiKey"] = api_key

    return headers


def fetch_response(cve_id: str) -> object:
    """Отримує інформацію про вразливість із NVD API."""
    try:
        response = requests.get(
            API_URL,
            params={"cveId": cve_id},
            headers=build_headers(),
            timeout=(3.05, 10),
            allow_redirects=False,
        )

        response.raise_for_status()

        if response.status_code != 200:
            raise ValueError(f"Неочікуваний HTTP-статус: {response.status_code}")

        return response.json()

    except requests.exceptions.Timeout:
        raise ValueError("Перевищено час очікування відповіді.") from None

    except requests.exceptions.ConnectionError:
        raise ValueError("Помилка підключення до NVD API.") from None

    except requests.exceptions.HTTPError as error:
        status = (
            error.response.status_code if error.response is not None else "невідомий"
        )
        raise ValueError(f"HTTP-помилка: {status}") from None

    except requests.exceptions.JSONDecodeError:
        raise ValueError("Отримано некоректний JSON.") from None

    except requests.exceptions.RequestException:
        raise ValueError("Помилка мережевого запиту.") from None
