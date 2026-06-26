from functools import lru_cache

from langchain_core.messages import SystemMessage
from chatbot.config import llm
from chatbot.application.prompts import RECOMMEND_PROMPT
from chatbot.application.tools import get_similar_movies
from chatbot.state import ChatState

RECOMMEND_TOOLS = [get_similar_movies]


@lru_cache(maxsize=1)
def _model():
    return llm().bind_tools(RECOMMEND_TOOLS)


def recommend_node(state: ChatState) -> dict:
    entity_id = state.get("entity_id", "")
    prompt = RECOMMEND_PROMPT.format(entity_id=entity_id)
    messages = [SystemMessage(content=prompt)] + state["messages"]
    return {"messages": [_model().invoke(messages)]}
