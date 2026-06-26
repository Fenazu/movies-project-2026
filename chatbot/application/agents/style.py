from functools import lru_cache

from langchain_core.messages import SystemMessage
from chatbot.config import llm
from chatbot.application.prompts import STYLE_PROMPT
from chatbot.application.tools import get_genre_vector, get_movies_by_genre
from chatbot.state import ChatState

STYLE_TOOLS = [get_genre_vector, get_movies_by_genre]


@lru_cache(maxsize=1)
def _model():
    return llm().bind_tools(STYLE_TOOLS)


def style_node(state: ChatState) -> dict:
    entity_id = state.get("entity_id", "")
    prompt = STYLE_PROMPT.format(entity_id=entity_id)
    messages = [SystemMessage(content=prompt)] + state["messages"]
    return {"messages": [_model().invoke(messages)]}
