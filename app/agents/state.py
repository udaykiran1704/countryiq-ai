from typing import TypedDict

from app.schemas.country import CountryInfo


class AgentState(TypedDict, total=False):
    question: str
    country: str | None
    requested_fields: list[str]
    is_valid: bool
    clarification: str | None
    country_data: CountryInfo | None
    answer: str | None
    error: str | None
