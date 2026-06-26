from functools import lru_cache

from langchain_core.messages import SystemMessage
from chatbot.config import llm
from chatbot.application.prompts import STYLE_BY_GENRE_PROMPT
from chatbot.application.tools import get_movies_by_genre
from chatbot.state import ChatState

STYLE_BY_GENRE_TOOLS = [get_movies_by_genre]


@lru_cache(maxsize=1)
def _model():
    return llm().bind_tools(STYLE_BY_GENRE_TOOLS)


def style_by_genre_node(state: ChatState) -> dict:
    genre_name = state.get("genre_name", "")
    prompt = STYLE_BY_GENRE_PROMPT.format(genre_name=genre_name)
    messages = [SystemMessage(content=prompt)] + state["messages"]
    return {"messages": [_model().invoke(messages)]}
