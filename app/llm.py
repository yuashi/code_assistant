from app import config


def get_llm(temperature: float = 0.1):
    if config.LLM_PROVIDER == "groq":
        from langchain_groq import ChatGroq
        if not config.GROQ_API_KEY:
            raise RuntimeError(
                "GROQ_API_KEY is not set."
            )
        return ChatGroq(
            model=config.GROQ_MODEL,
            temperature=temperature,
            api_key=config.GROQ_API_KEY,
        )

    raise ValueError(f"Unknown LLM_PROVIDER: {config.LLM_PROVIDER}")