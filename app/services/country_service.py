import json
import logging
from pathlib import Path

import httpx

from app.core.config import settings
from app.schemas.country import CountryInfo
from app.utils.exceptions import (
    AmbiguousCountryError,
    CountryAPIError,
    CountryNotFoundError,
)

logger = logging.getLogger(__name__)

DATA_FILE = Path(__file__).parent.parent / "data" / "countries.json"

_local_countries: list[dict] | None = None


def _load_local_data() -> list[dict]:
    global _local_countries
    if _local_countries is None:
        with open(DATA_FILE, encoding="utf-8") as f:
            _local_countries = json.load(f)
        logger.info("Loaded %d countries from local dataset", len(_local_countries))
    return _local_countries


def _search_local(country_name: str) -> list[dict]:
    countries = _load_local_data()
    query = country_name.strip().lower()
    matches = []
    for c in countries:
        name_data = c.get("name", {})
        common = (name_data.get("common") or "").lower()
        official = (name_data.get("official") or "").lower()
        if query in common or query in official:
            matches.append(c)
    return matches


class CountryService:
    def __init__(self, client: httpx.AsyncClient | None = None):
        self._external_client = client

    async def _get_client(self) -> httpx.AsyncClient:
        if self._external_client:
            return self._external_client
        return httpx.AsyncClient(timeout=settings.COUNTRY_API_TIMEOUT, follow_redirects=True)

    async def get_country(self, country_name: str) -> list[CountryInfo]:
        try:
            return await self._get_country_from_api(country_name)
        except (CountryNotFoundError, AmbiguousCountryError):
            raise
        except Exception:
            logger.info("REST Countries API unavailable, using local dataset")
            return self._get_country_local(country_name)

    async def _get_country_from_api(self, country_name: str) -> list[CountryInfo]:
        url = settings.COUNTRY_API_BASE_URL
        params = {"q": country_name.strip()}
        headers = {}

        if settings.COUNTRY_API_KEY:
            headers["Authorization"] = f"Bearer {settings.COUNTRY_API_KEY}"

        client = await self._get_client()
        should_close = self._external_client is None

        try:
            response = await client.get(url, params=params, headers=headers)

            if response.status_code == 404:
                raise CountryNotFoundError(
                    f"Country '{country_name}' not found in REST Countries API."
                )

            response.raise_for_status()
            payload = response.json()

            # v5 API wraps data in {"success": true, "data": [...]}
            if isinstance(payload, dict):
                if payload.get("success") is False:
                    errors = payload.get("errors", [])
                    msg = errors[0].get("message", "API error") if errors else "API error"
                    raise CountryAPIError(msg)
                data_list = payload.get("data")
                if data_list is None:
                    raise CountryAPIError("No data returned from API.")
                if not isinstance(data_list, list):
                    data_list = [data_list]
                payload = data_list

            if not isinstance(payload, list):
                raise CountryAPIError("Unexpected API response format.")

            results = [
                CountryInfo.from_api(item)
                for item in payload
                if isinstance(item, dict)
            ]

            if not results:
                raise CountryNotFoundError(
                    f"No valid country data returned for '{country_name}'."
                )

            return results

        except (CountryNotFoundError, AmbiguousCountryError, CountryAPIError):
            raise
        except httpx.TimeoutException as exc:
            raise CountryAPIError(
                "Country API request timed out. Please try again."
            ) from exc
        except httpx.HTTPStatusError as exc:
            raise CountryAPIError(
                f"Country API returned HTTP {exc.response.status_code}."
            ) from exc
        except (httpx.RequestError, ValueError) as exc:
            raise CountryAPIError(
                "Unable to retrieve country information."
            ) from exc
        finally:
            if should_close:
                await client.aclose()

    def _get_country_local(self, country_name: str) -> list[CountryInfo]:
        matches = _search_local(country_name)

        if not matches:
            raise CountryNotFoundError(
                f"Country '{country_name}' not found."
            )

        return [CountryInfo.from_api(item) for item in matches]

    async def search_country(self, country_name: str) -> CountryInfo:
        results = await self.get_country(country_name)

        if len(results) == 1:
            return results[0]

        exact = [
            r for r in results
            if r.name.lower() == country_name.strip().lower()
            or (r.official_name and r.official_name.lower() == country_name.strip().lower())
        ]
        if len(exact) == 1:
            return exact[0]

        if len(results) > 1:
            names = [r.name for r in results]
            raise AmbiguousCountryError(
                f"Multiple countries matched '{country_name}'. "
                f"Did you mean: {', '.join(names)}?",
                matches=names,
            )

        return results[0]
