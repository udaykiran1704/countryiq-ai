import json
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "version" in data


def test_ready():
    response = client.get("/ready")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "checks" in data


def test_query_success():
    mock_result = {
        "question": "What is the capital of Germany?",
        "country": "Germany",
        "requested_fields": ["capital"],
        "is_valid": True,
        "country_data": None,
        "answer": "The capital of Germany is Berlin.",
    }

    with patch("app.api.routes.agent") as mock_agent:
        mock_agent.ainvoke = AsyncMock(return_value=mock_result)
        response = client.post(
            "/api/v1/query",
            json={"question": "What is the capital of Germany?"},
        )

    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert "Berlin" in data["answer"]


def test_query_error_response():
    mock_result = {
        "question": "Population of XYZABC?",
        "country": "XYZABC",
        "error": "Country 'XYZABC' was not found.",
    }

    with patch("app.api.routes.agent") as mock_agent:
        mock_agent.ainvoke = AsyncMock(return_value=mock_result)
        response = client.post(
            "/api/v1/query",
            json={"question": "Population of XYZABC?"},
        )

    assert response.status_code == 200
    data = response.json()
    assert data["success"] is False
    assert "not found" in data["error"].lower()


def test_query_empty_question():
    response = client.post("/api/v1/query", json={"question": ""})
    assert response.status_code == 422


def test_query_missing_question():
    response = client.post("/api/v1/query", json={})
    assert response.status_code == 422


def test_query_too_long():
    response = client.post("/api/v1/query", json={"question": "x" * 501})
    assert response.status_code == 422


def test_query_malformed_json():
    response = client.post(
        "/api/v1/query",
        content="not json",
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 422


def test_query_agent_exception():
    with patch("app.api.routes.agent") as mock_agent:
        mock_agent.ainvoke = AsyncMock(side_effect=Exception("boom"))
        response = client.post(
            "/api/v1/query",
            json={"question": "Capital of France?"},
        )

    assert response.status_code == 500


def test_query_with_country_data():
    from app.schemas.country import CountryInfo

    country = CountryInfo(
        name="Japan",
        official_name="Japan",
        capital=["Tokyo"],
        population=125836021,
        currencies={"JPY": "Japanese yen"},
        region="Asia",
        languages=["Japanese"],
        country_code="JPN",
    )

    mock_result = {
        "question": "Currency of Japan?",
        "country": "Japan",
        "requested_fields": ["currencies"],
        "is_valid": True,
        "country_data": country,
        "answer": "The currency of Japan is the Japanese yen (JPY).",
    }

    with patch("app.api.routes.agent") as mock_agent:
        mock_agent.ainvoke = AsyncMock(return_value=mock_result)
        response = client.post(
            "/api/v1/query",
            json={"question": "Currency of Japan?"},
        )

    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["data"] is not None
    assert "JPY" in str(data["data"])


def test_query_clarification_response():
    mock_result = {
        "question": "What is the weather?",
        "clarification": "Please ask about a specific country.",
        "is_valid": False,
    }

    with patch("app.api.routes.agent") as mock_agent:
        mock_agent.ainvoke = AsyncMock(return_value=mock_result)
        response = client.post(
            "/api/v1/query",
            json={"question": "What is the weather?"},
        )

    assert response.status_code == 200
    data = response.json()
    assert data["success"] is False


def test_frontend_home():
    response = client.get("/")
    assert response.status_code == 200
    assert "CountryIQ" in response.text
    assert "Start Exploring" in response.text


def test_frontend_has_example_cards():
    response = client.get("/")
    assert "Capital &" in response.text and "population of Brazil?" in response.text
    assert "What currency does Japan use?" in response.text


def test_docs_endpoint():
    response = client.get("/docs")
    assert response.status_code == 200


def test_openapi_schema():
    response = client.get("/openapi.json")
    assert response.status_code == 200
    schema = response.json()
    assert "/api/v1/query" in schema["paths"]
    assert "/health" in schema["paths"]
