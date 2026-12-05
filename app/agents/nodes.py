import json
import logging

from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.prompts import INTENT_SYSTEM_PROMPT, SYNTHESIS_SYSTEM_PROMPT
from app.agents.state import AgentState
from app.llm.factory import create_llm
from app.services.country_service import CountryService
from app.utils.exceptions import (
    AmbiguousCountryError,
    CountryAPIError,
    CountryNotFoundError,
)

logger = logging.getLogger(__name__)

_llm = None


def get_llm():
    global _llm
    if _llm is None:
        _llm = create_llm()
    return _llm


async def identify_intent(state: AgentState) -> AgentState:
    question = state["question"]
    logger.info("Identifying intent for: %s", question[:100])

    try:
        llm = get_llm()
        messages = [
            SystemMessage(content=INTENT_SYSTEM_PROMPT),
            HumanMessage(content=f"User question: {question}"),
        ]
        response = await llm.ainvoke(messages)
        raw = response.content
        content = raw if isinstance(raw, str) else "".join(
            p.get("text", "") if isinstance(p, dict) else str(p) for p in raw
        )
        content = content.strip()

        if content.startswith("```"):
            content = content.split("```")[1]
            if content.startswith("json"):
                content = content[4:]
            content = content.strip()

        parsed = json.loads(content)

        return {
            **state,
            "country": parsed.get("country"),
            "requested_fields": parsed.get("fields", []),
            "is_valid": parsed.get("is_valid", False),
            "clarification": parsed.get("clarification"),
        }
    except (json.JSONDecodeError, KeyError, TypeError) as exc:
        logger.error("Failed to parse intent response: %s", exc)
        return {
            **state,
            "is_valid": False,
            "error": "I couldn't understand your question. Please ask about a specific country.",
        }
    except Exception as exc:
        logger.error("Intent identification failed: %s", exc)
        return {
            **state,
            "is_valid": False,
            "error": "An error occurred while processing your question. Please try again.",
        }


async def fetch_country(state: AgentState) -> AgentState:
    country_name = state.get("country")
    if not country_name:
        return {
            **state,
            "error": "No country identified in your question.",
        }

    logger.info("Fetching data for country: %s", country_name)

    try:
        service = CountryService()
        country_info = await service.search_country(country_name)
        return {
            **state,
            "country_data": country_info,
            "country": country_info.name,
        }
    except CountryNotFoundError:
        return {
            **state,
            "error": f"Country '{country_name}' was not found. Please check the spelling and try again.",
        }
    except AmbiguousCountryError as exc:
        return {
            **state,
            "error": str(exc),
        }
    except CountryAPIError as exc:
        logger.error("Country API error: %s", exc)
        return {
            **state,
            "error": f"Unable to retrieve country data: {exc}",
        }


async def synthesize_answer(state: AgentState) -> AgentState:
    country_data = state.get("country_data")
    if not country_data:
        return state

    requested_fields = state.get("requested_fields", [])
    question = state["question"]

    logger.info("Synthesizing answer for %s, fields: %s", country_data.name, requested_fields)

    data_dict = {}
    for field in requested_fields:
        value = getattr(country_data, field, None)
        if value is not None and value != [] and value != {}:
            data_dict[field] = value
        else:
            data_dict[field] = "Data unavailable"

    if not data_dict:
        data_dict = country_data.model_dump(exclude_none=True)

    data_text = json.dumps(data_dict, indent=2, default=str)

    try:
        llm = get_llm()
        messages = [
            SystemMessage(content=SYNTHESIS_SYSTEM_PROMPT),
            HumanMessage(
                content=(
                    f"User question: {question}\n\n"
                    f"Country: {country_data.name}\n"
                    f"Retrieved data:\n{data_text}\n\n"
                    f"Compose a clear answer using ONLY the data above."
                )
            ),
        ]
        response = await llm.ainvoke(messages)
        raw = response.content
        answer = raw if isinstance(raw, str) else "".join(
            p.get("text", "") if isinstance(p, dict) else str(p) for p in raw
        )
        return {
            **state,
            "answer": answer.strip(),
        }
    except Exception as exc:
        logger.error("Synthesis failed: %s", exc)
        lines = [f"Here's what I found about {country_data.name}:"]
        for field, value in data_dict.items():
            lines.append(f"- {field.replace('_', ' ').title()}: {value}")
        return {
            **state,
            "answer": "\n".join(lines),
        }
