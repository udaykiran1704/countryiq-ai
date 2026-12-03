class AgentError(Exception):
    pass


class CountryNotFoundError(AgentError):
    pass


class CountryAPIError(AgentError):
    pass


class AmbiguousCountryError(AgentError):
    def __init__(self, message: str, matches: list[str] | None = None):
        super().__init__(message)
        self.matches = matches or []


class IntentIdentificationError(AgentError):
    pass


class UnsupportedIntentError(AgentError):
    pass


class AnswerGenerationError(AgentError):
    pass
