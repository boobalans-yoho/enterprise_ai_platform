import requests
from typing import Any


def fetch_external_data(
    url: str,
    params: dict | None = None,
    timeout: int = 10
) -> dict[str, Any]:

    try:
        response = requests.get(
            url,
            params=params,
            timeout=timeout
        )

        response.raise_for_status()

        return {
            "success": True,
            "status_code": response.status_code,
            "data": response.json()
        }

    except requests.Timeout:
        return {
            "success": False,
            "error": "External API request timed out"
        }

    except requests.HTTPError as error:
        return {
            "success": False,
            "error": str(error),
            "status_code": (
                error.response.status_code
                if error.response is not None
                else None
            )
        }

    except requests.RequestException as error:
        return {
            "success": False,
            "error": str(error)
        }

    except ValueError:
        return {
            "success": False,
            "error": "External API returned invalid JSON"
        }