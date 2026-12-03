from pydantic import BaseModel, Field


class CountryInfo(BaseModel):
    name: str
    official_name: str | None = None
    capital: list[str] = Field(default_factory=list)
    population: int | None = None
    currencies: dict[str, str] = Field(default_factory=dict)
    region: str | None = None
    subregion: str | None = None
    languages: list[str] = Field(default_factory=list)
    country_code: str | None = None
    flag_emoji: str | None = None
    flag_url: str | None = None

    @classmethod
    def from_api(cls, data: dict) -> "CountryInfo":
        name_data = data.get("name") or {}

        currencies_raw = data.get("currencies") or {}
        currencies = {}
        for code, currency in currencies_raw.items():
            if isinstance(currency, dict):
                currencies[code] = currency.get("name", code)

        languages_raw = data.get("languages") or {}
        flags_data = data.get("flags") or {}

        return cls(
            name=name_data.get("common", "Unknown"),
            official_name=name_data.get("official"),
            capital=data.get("capital") or [],
            population=data.get("population"),
            currencies=currencies,
            region=data.get("region"),
            subregion=data.get("subregion"),
            languages=list(languages_raw.values()),
            country_code=data.get("cca3"),
            flag_emoji=data.get("flag"),
            flag_url=flags_data.get("png"),
        )


class CountryQueryRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)


class CountryQueryResponse(BaseModel):
    question: str
    answer: str
    country: str | None = None
    data: dict | None = None
    requested_fields: list[str] = Field(default_factory=list)
    success: bool
    error: str | None = None
    source: str = "REST Countries API"
