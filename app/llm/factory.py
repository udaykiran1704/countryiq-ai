from langchain_core.language_models import BaseChatModel

from app.core.config import settings


def create_llm() -> BaseChatModel:
    provider = settings.LLM_PROVIDER.lower()
    api_key = settings.LLM_API_KEY
    model = settings.LLM_MODEL
    temperature = settings.LLM_TEMPERATURE

    if not api_key:
        raise ValueError(
            f"LLM_API_KEY is required for provider '{provider}'. "
            "Set it in .env or as an environment variable."
        )

    if provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(
            model=model,
            google_api_key=api_key,
            temperature=temperature,
        )

    if provider == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model=model,
            api_key=api_key,
            temperature=temperature,
        )

    if provider == "anthropic":
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(
            model=model,
            api_key=api_key,
            temperature=temperature,
        )

    raise ValueError(
        f"Unsupported LLM provider: '{provider}'. "
        "Supported providers: gemini, openai, anthropic."
    )
