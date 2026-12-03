# CountryIQ AI

An AI-powered country information agent that answers natural-language questions about countries using REST Countries API v3.1 and a LangGraph agentic workflow.

**Stack:** Python | FastAPI | LangGraph | LangChain | Gemini/OpenAI/Anthropic | HTTPX | Pydantic v2 | Pytest | Docker

## Architecture

```
User Question
     |
     v
POST /api/v1/query (FastAPI)
     |
     v
+---------------------------+
|  LangGraph Workflow       |
|                           |
|  1. identify_intent       |  <-- LLM extracts country + fields
|       |                   |
|  2. fetch_country         |  <-- REST Countries API v3.1
|       |                   |
|  3. synthesize_answer     |  <-- LLM generates grounded answer
+---------------------------+
     |
     v
JSON Response (answer + structured data)
```

**Three-node LangGraph workflow:**
1. **Intent Identification** - Extracts country name and requested fields using structured LLM output
2. **Tool Invocation** - Calls REST Countries API, handles errors, normalizes data into Pydantic models
3. **Answer Synthesis** - Generates a concise response using only the retrieved data (no hallucination)

Conditional routing handles invalid input, missing countries, ambiguous matches, and upstream failures at each stage.

## Project Structure

```
countryiq-ai/
├── app/
│   ├── main.py                 # FastAPI application, middleware, health endpoints
│   ├── api/routes.py           # POST /api/v1/query endpoint
│   ├── agents/
│   │   ├── graph.py            # LangGraph StateGraph definition and compilation
│   │   ├── nodes.py            # identify_intent, fetch_country, synthesize_answer
│   │   ├── state.py            # Typed AgentState definition
│   │   └── prompts.py          # System prompts for intent and synthesis nodes
│   ├── services/
│   │   └── country_service.py  # REST Countries API client with async HTTPX
│   ├── schemas/
│   │   └── country.py          # Pydantic models (CountryInfo, request/response)
│   ├── core/config.py          # Settings via pydantic-settings
│   ├── llm/factory.py          # Provider-agnostic LLM factory
│   └── utils/exceptions.py     # Custom exception hierarchy
├── tests/
│   ├── conftest.py             # Shared test fixtures
│   ├── test_country_service.py # Service layer tests with mocked HTTP
│   ├── test_graph.py           # LangGraph node tests
│   └── test_api.py             # FastAPI endpoint tests
├── Dockerfile
├── requirements.txt
├── .env.example
├── pytest.ini
└── README.md
```

## Setup

### Prerequisites
- Python 3.11+
- An API key for one of: Google Gemini, OpenAI, or Anthropic

### Local Development

```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/countryiq-ai.git
cd countryiq-ai

# Create virtual environment
python -m venv venv

# Activate (Windows PowerShell)
.\venv\Scripts\Activate.ps1

# Activate (Linux/macOS)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your API key and preferred LLM provider
```

### Environment Variables

| Variable | Default | Description |
|---|---|---|
| `LLM_PROVIDER` | `gemini` | LLM provider: `gemini`, `openai`, or `anthropic` |
| `LLM_MODEL` | `gemini-2.0-flash` | Model name for the selected provider |
| `LLM_API_KEY` | - | Your API key (required) |
| `LLM_TEMPERATURE` | `0.0` | LLM temperature for deterministic output |
| `COUNTRY_API_BASE_URL` | `https://restcountries.com/v3.1` | REST Countries API base URL |
| `COUNTRY_API_TIMEOUT` | `10` | HTTP timeout in seconds |
| `MAX_QUERY_LENGTH` | `500` | Maximum question length |

### Run the API

```bash
uvicorn app.main:app --reload --port 8000
```

Then open:
- **Swagger UI:** http://localhost:8000/docs
- **Health check:** http://localhost:8000/health
- **Readiness:** http://localhost:8000/ready

## API

### POST /api/v1/query

**Request:**
```json
{"question": "What is the capital and population of Brazil?"}
```

**Response:**
```json
{
  "question": "What is the capital and population of Brazil?",
  "answer": "The capital of Brazil is Brasilia. Its population is approximately 212,559,417.",
  "country": "Brazil",
  "data": {
    "capital": ["Brasilia"],
    "population": 212559417
  },
  "requested_fields": ["capital", "population"],
  "success": true,
  "error": null,
  "source": "REST Countries API"
}
```

### Error Scenarios

| Scenario | Behavior |
|---|---|
| Empty/missing question | 422 validation error |
| Country not found | `success: false` with helpful message |
| Ambiguous match (e.g., "Congo") | Asks user to specify which country |
| Missing API field | States field is unavailable |
| REST API timeout/5xx | Controlled upstream error message |
| LLM failure | Fallback to structured data display |

## Tests

```bash
# Run all tests
pytest

# With coverage
pytest --cov=app --cov-report=term-missing

# Specific test file
pytest tests/test_country_service.py -v
```

Tests use mocked HTTP responses and LLM calls — no live API or LLM key needed.

## Docker

```bash
# Build
docker build -t countryiq-ai .

# Run
docker run -p 8000:8000 --env-file .env countryiq-ai
```

## Deployment (Google Cloud Run)

```bash
# Build and push to Artifact Registry
gcloud builds submit --tag gcr.io/PROJECT_ID/countryiq-ai

# Deploy
gcloud run deploy countryiq-ai \
  --image gcr.io/PROJECT_ID/countryiq-ai \
  --platform managed \
  --region asia-south1 \
  --allow-unauthenticated \
  --set-env-vars LLM_PROVIDER=gemini,LLM_MODEL=gemini-2.0-flash \
  --set-secrets LLM_API_KEY=llm-api-key:latest \
  --min-instances 0 \
  --max-instances 3
```

## Limitations and Trade-offs

- REST Countries data can be delayed, incomplete, or temporarily unavailable
- Country-name matching can be ambiguous (e.g., "Congo" matches two countries)
- LLM synthesis is constrained to retrieved API data to prevent hallucination
- No persistent history, database, or user authentication
- No RAG or embeddings (not required by assignment scope)
- Single LLM provider at runtime; switching requires config change and restart
