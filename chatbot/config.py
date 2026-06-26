import os
from functools import lru_cache
from langchain_openai import ChatOpenAI

MODEL = "gpt-4.1-mini"


@lru_cache(maxsize=None)
def llm(temperature: float = 0) -> ChatOpenAI:
    return ChatOpenAI(
        model=MODEL,
        temperature=temperature,
        api_key=os.environ.get("FUEL_API_KEY"),
        base_url=os.environ.get("BASE_URL"),
    )
