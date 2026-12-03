from urllib.parse import quote

import httpx

from app.core.config import settings
from app.schemas.country import CountryInfo
from app.utils.exceptions import (
    AmbiguousCountryError,
    CountryAPIError,
    CountryNotFoundError,
)

FIELDS = "name,capital,population,currencies,region,subregion,languages,cca3,flags,flag"


class CountryService:
    def __init__(self, client: httpx.AsyncClient | None = None):
        self._external_client = client

    async def _get_client(self) -> httpx.AsyncClient:
        if self._external_client:
            return self._external_client
        return httpx.AsyncClient(timeout=settings.COUNTRY_API_TIMEOUT)

    async def get_country(self, country_name: str) -> list[CountryInfo]:
        encoded_name = quote(country_name.strip(), safe="")
        url = f"{settings.COUNTRY_API_BASE_URL}/name/{encoded_name}"
        params = {"fields": FIELDS}

        client = await self._get_client()
        should_close = self._external_client is None

        try:
            response = await client.get(url, params=params)

            if response.status_code == 404:
                raise CountryNotFoundError(
                    f"Country '{country_name}' not found in REST Countries API."
                )

            response.raise_for_status()
            payload = response.json()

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
