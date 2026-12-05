import httpx
import pytest

from app.schemas.country import CountryInfo
from app.services.country_service import CountryService
from app.utils.exceptions import (
    AmbiguousCountryError,
    CountryAPIError,
    CountryNotFoundError,
)


@pytest.mark.asyncio
async def test_get_country_success(germany_api_response):
    async def handler(request):
        return httpx.Response(200, json=germany_api_response)

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as client:
        service = CountryService(client=client)
        result = await service.get_country("Germany")

    assert len(result) == 1
    assert result[0].name == "Germany"
    assert result[0].official_name == "Federal Republic of Germany"
    assert result[0].capital == ["Berlin"]
    assert result[0].population == 83240525
    assert result[0].currencies["EUR"] == "Euro"
    assert "German" in result[0].languages
    assert result[0].country_code == "DEU"


@pytest.mark.asyncio
async def test_get_country_japan_currency(japan_api_response):
    async def handler(request):
        return httpx.Response(200, json=japan_api_response)

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as client:
        service = CountryService(client=client)
        result = await service.get_country("Japan")

    assert result[0].currencies["JPY"] == "Japanese yen"
    assert result[0].capital == ["Tokyo"]


@pytest.mark.asyncio
async def test_get_country_brazil(brazil_api_response):
    async def handler(request):
        return httpx.Response(200, json=brazil_api_response)

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as client:
        service = CountryService(client=client)
        result = await service.get_country("Brazil")

    assert result[0].name == "Brazil"
    assert result[0].capital == ["Brasília"]
    assert result[0].population == 212559417


@pytest.mark.asyncio
async def test_country_not_found():
    async def handler(request):
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as client:
        service = CountryService(client=client)
        with pytest.raises(CountryNotFoundError):
            await service.get_country("XYZABC")


@pytest.mark.asyncio
async def test_country_api_timeout():
    async def handler(request):
        raise httpx.ReadTimeout("timed out")

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as client:
        service = CountryService(client=client)
        with pytest.raises(CountryAPIError, match="timed out"):
            await service._get_country_from_api("Germany")


@pytest.mark.asyncio
async def test_country_api_server_error():
    async def handler(request):
        return httpx.Response(500)

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as client:
        service = CountryService(client=client)
        with pytest.raises(CountryAPIError, match="500"):
            await service._get_country_from_api("Germany")


@pytest.mark.asyncio
async def test_ambiguous_country(congo_ambiguous_response):
    async def handler(request):
        return httpx.Response(200, json=congo_ambiguous_response)

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as client:
        service = CountryService(client=client)
        with pytest.raises(AmbiguousCountryError) as exc_info:
            await service.search_country("Congo")

    assert "DR Congo" in exc_info.value.matches
    assert "Republic of the Congo" in exc_info.value.matches


@pytest.mark.asyncio
async def test_partial_data(partial_data_response):
    async def handler(request):
        return httpx.Response(200, json=partial_data_response)

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as client:
        service = CountryService(client=client)
        result = await service.get_country("TestCountry")

    assert result[0].name == "TestCountry"
    assert result[0].capital == []
    assert result[0].population is None
    assert result[0].currencies == {}
    assert result[0].languages == []


@pytest.mark.asyncio
async def test_unexpected_response_format():
    async def handler(request):
        return httpx.Response(200, json={"not": "a list"})

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as client:
        service = CountryService(client=client)
        with pytest.raises(CountryAPIError, match="No data returned"):
            await service._get_country_from_api("Germany")


@pytest.mark.asyncio
async def test_country_info_from_api():
    raw = {
        "name": {"common": "India", "official": "Republic of India"},
        "capital": ["New Delhi"],
        "population": 1380004385,
        "currencies": {"INR": {"name": "Indian rupee", "symbol": "₹"}},
        "region": "Asia",
        "subregion": "Southern Asia",
        "languages": {"eng": "English", "hin": "Hindi"},
        "cca3": "IND",
        "flag": "🇮🇳",
        "flags": {"png": "https://flagcdn.com/w320/in.png"},
    }
    info = CountryInfo.from_api(raw)
    assert info.name == "India"
    assert info.languages == ["English", "Hindi"]
    assert info.currencies == {"INR": "Indian rupee"}
    assert info.flag_emoji == "🇮🇳"


@pytest.mark.asyncio
async def test_search_country_exact_match(germany_api_response):
    async def handler(request):
        return httpx.Response(200, json=germany_api_response)

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as client:
        service = CountryService(client=client)
        result = await service.search_country("Germany")

    assert result.name == "Germany"


@pytest.mark.asyncio
async def test_url_encoding_special_characters(germany_api_response):
    captured_urls = []

    async def handler(request):
        captured_urls.append(str(request.url))
        return httpx.Response(200, json=germany_api_response)

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as client:
        service = CountryService(client=client)
        await service.get_country("Côte d'Ivoire")

    assert "C%C3%B4te" in captured_urls[0] and "Ivoire" in captured_urls[0]
