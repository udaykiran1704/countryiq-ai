import json
from unittest.mock import AsyncMock, patch

import pytest

from app.agents.nodes import fetch_country, identify_intent, synthesize_answer


class FakeLLMResponse:
    def __init__(self, content):
        self.content = content


@pytest.mark.asyncio
async def test_identify_intent_valid():
    mock_response = FakeLLMResponse(json.dumps({
        "country": "Germany",
        "fields": ["population"],
        "is_valid": True,
        "clarification": None,
    }))

    mock_llm = AsyncMock()
    mock_llm.ainvoke.return_value = mock_response

    with patch("app.agents.nodes.get_llm", return_value=mock_llm):
        result = await identify_intent({"question": "What is the population of Germany?"})

    assert result["country"] == "Germany"
    assert result["requested_fields"] == ["population"]
    assert result["is_valid"] is True


@pytest.mark.asyncio
async def test_identify_intent_invalid_question():
    mock_response = FakeLLMResponse(json.dumps({
        "country": None,
        "fields": [],
        "is_valid": False,
        "clarification": "Please ask about a specific country.",
    }))

    mock_llm = AsyncMock()
    mock_llm.ainvoke.return_value = mock_response

    with patch("app.agents.nodes.get_llm", return_value=mock_llm):
        result = await identify_intent({"question": "What is the weather?"})

    assert result["is_valid"] is False
    assert result["clarification"] is not None


@pytest.mark.asyncio
async def test_identify_intent_malformed_json():
    mock_response = FakeLLMResponse("not json at all")
    mock_llm = AsyncMock()
    mock_llm.ainvoke.return_value = mock_response

    with patch("app.agents.nodes.get_llm", return_value=mock_llm):
        result = await identify_intent({"question": "Capital of France?"})

    assert result["is_valid"] is False
    assert result.get("error") is not None


@pytest.mark.asyncio
async def test_identify_intent_code_block_json():
    mock_response = FakeLLMResponse('```json\n{"country": "France", "fields": ["capital"], "is_valid": true, "clarification": null}\n```')
    mock_llm = AsyncMock()
    mock_llm.ainvoke.return_value = mock_response

    with patch("app.agents.nodes.get_llm", return_value=mock_llm):
        result = await identify_intent({"question": "Capital of France?"})

    assert result["country"] == "France"
    assert result["is_valid"] is True


@pytest.mark.asyncio
async def test_fetch_country_success(germany_api_response):
    import httpx
    async def handler(request):
        return httpx.Response(200, json=germany_api_response)

    transport = httpx.MockTransport(handler)

    with patch("app.agents.nodes.CountryService") as MockService:
        from app.schemas.country import CountryInfo
        mock_instance = AsyncMock()
        mock_instance.search_country.return_value = CountryInfo.from_api(germany_api_response[0])
        MockService.return_value = mock_instance

        result = await fetch_country({
            "question": "Population of Germany?",
            "country": "Germany",
            "requested_fields": ["population"],
            "is_valid": True,
        })

    assert result["country"] == "Germany"
    assert result["country_data"] is not None
    assert result["country_data"].population == 83240525


@pytest.mark.asyncio
async def test_fetch_country_not_found():
    with patch("app.agents.nodes.CountryService") as MockService:
        from app.utils.exceptions import CountryNotFoundError
        mock_instance = AsyncMock()
        mock_instance.search_country.side_effect = CountryNotFoundError("Not found")
        MockService.return_value = mock_instance

        result = await fetch_country({
            "question": "Population of XYZABC?",
            "country": "XYZABC",
            "requested_fields": ["population"],
            "is_valid": True,
        })

    assert result.get("error") is not None
    assert "not found" in result["error"].lower()


@pytest.mark.asyncio
async def test_fetch_country_no_country():
    result = await fetch_country({
        "question": "Hello",
        "country": None,
        "requested_fields": [],
        "is_valid": True,
    })
    assert result.get("error") is not None


@pytest.mark.asyncio
async def test_synthesize_answer_success():
    from app.schemas.country import CountryInfo

    country = CountryInfo(
        name="Germany",
        official_name="Federal Republic of Germany",
        capital=["Berlin"],
        population=83240525,
        currencies={"EUR": "Euro"},
        region="Europe",
        subregion="Western Europe",
        languages=["German"],
        country_code="DEU",
    )

    mock_response = FakeLLMResponse(
        "The population of Germany is 83,240,525. Its capital is Berlin."
    )
    mock_llm = AsyncMock()
    mock_llm.ainvoke.return_value = mock_response

    with patch("app.agents.nodes.get_llm", return_value=mock_llm):
        result = await synthesize_answer({
            "question": "What is the population of Germany?",
            "country": "Germany",
            "requested_fields": ["population", "capital"],
            "country_data": country,
        })

    assert result["answer"] is not None
    assert "Germany" in result["answer"]


@pytest.mark.asyncio
async def test_synthesize_answer_missing_field():
    from app.schemas.country import CountryInfo

    country = CountryInfo(
        name="TestCountry",
        capital=[],
        population=None,
        currencies={},
        languages=[],
    )

    mock_response = FakeLLMResponse(
        "The capital and population of TestCountry are unavailable."
    )
    mock_llm = AsyncMock()
    mock_llm.ainvoke.return_value = mock_response

    with patch("app.agents.nodes.get_llm", return_value=mock_llm):
        result = await synthesize_answer({
            "question": "Capital and population of TestCountry?",
            "country": "TestCountry",
            "requested_fields": ["capital", "population"],
            "country_data": country,
        })

    assert result["answer"] is not None


@pytest.mark.asyncio
async def test_synthesize_answer_no_data():
    result = await synthesize_answer({
        "question": "Something",
        "country_data": None,
    })
    assert result.get("answer") is None


@pytest.mark.asyncio
async def test_synthesize_answer_llm_failure():
    from app.schemas.country import CountryInfo

    country = CountryInfo(
        name="Germany",
        capital=["Berlin"],
        population=83240525,
        currencies={"EUR": "Euro"},
        languages=["German"],
    )

    mock_llm = AsyncMock()
    mock_llm.ainvoke.side_effect = Exception("LLM down")

    with patch("app.agents.nodes.get_llm", return_value=mock_llm):
        result = await synthesize_answer({
            "question": "Population of Germany?",
            "country": "Germany",
            "requested_fields": ["population"],
            "country_data": country,
        })

    assert result["answer"] is not None
    assert "Germany" in result["answer"]
