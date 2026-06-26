from functools import lru_cache

from langchain_core.messages import SystemMessage
from chatbot.config import llm
from chatbot.application.prompts import COMPARE_PROMPT
from chatbot.application.tools import get_genre_vector
from chatbot.state import ChatState

COMPARE_TOOLS = [get_genre_vector]


@lru_cache(maxsize=1)
def _model():
    return llm().bind_tools(COMPARE_TOOLS)


def compare_node(state: ChatState) -> dict:
    entity_id = state.get("entity_id", "")
    entity_id_2 = state.get("entity_id_2", "")
    prompt = COMPARE_PROMPT.format(entity_id=entity_id, entity_id_2=entity_id_2)
    messages = [SystemMessage(content=prompt)] + state["messages"]
    return {"messages": [_model().invoke(messages)]}
