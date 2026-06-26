import re
from functools import lru_cache

from langchain_core.messages import SystemMessage, ToolMessage
from langgraph.graph import END
from langgraph.types import Command

from chatbot.config import llm
from chatbot.application.prompts import ENTITY_RESOLVER_PROMPT, ENTITY_RESOLVER_COMPARE_PROMPT
from chatbot.application.tools import resolve_entity
from chatbot.state import ChatState

ENTITY_RESOLVER_TOOLS = [resolve_entity]


@lru_cache(maxsize=1)
def _model():
    return llm().bind_tools(ENTITY_RESOLVER_TOOLS)


def entity_resolver_node(state: ChatState) -> Command:
    intent = state.get("intent")
    messages = state["messages"]

    if intent == "compare_movies":
        # Second pass: both resolve_entity results are available
        for i, msg in enumerate(reversed(messages)):
            idx = len(messages) - 1 - i
            if not getattr(msg, "tool_calls", None):
                continue
            resolve_calls = [tc for tc in msg.tool_calls if tc["name"] == "resolve_entity"]
            if len(resolve_calls) < 2:
                continue
            tool_results = {
                tm.tool_call_id: tm.content.strip()
                for tm in messages[idx + 1:]
                if isinstance(tm, ToolMessage) and tm.name == "resolve_entity"
            }
            if len(tool_results) < 2:
                break
            ids = [tool_results.get(tc["id"], "") for tc in resolve_calls]
            if all(re.match(r"^Q\d+$", qid) for qid in ids):
                return Command(
                    update={"entity_id": ids[0], "entity_id_2": ids[1], "awaiting_disambiguation": False},
                    goto="compare",
                )
            break

        # First pass: trigger two parallel tool calls
        prompt = ENTITY_RESOLVER_COMPARE_PROMPT.format(
            movie_name=state.get("movie_name", ""),
            movie_name_2=state.get("movie_name_2", ""),
        )
        ai_msg = _model().invoke([SystemMessage(content=prompt)] + messages)
        goto = "entity_resolver_tools" if getattr(ai_msg, "tool_calls", None) else END
        return Command(update={"messages": [ai_msg]}, goto=goto)

    # Single-movie resolution (find_similar, style_recommendation)
    for msg in reversed(messages):
        if isinstance(msg, ToolMessage) and msg.name == "resolve_entity":
            if re.match(r"^Q\d+$", msg.content.strip()):
                goto = "style" if intent == "style_recommendation" else "recommend"
                return Command(
                    update={"entity_id": msg.content.strip(), "awaiting_disambiguation": False},
                    goto=goto,
                )
            prompt = ENTITY_RESOLVER_PROMPT.format(movie_name=state.get("movie_name", ""))
            ai_msg = _model().invoke([SystemMessage(content=prompt)] + messages)
            goto = "disambiguate" if msg.content.startswith("Multiple matches") else END
            return Command(update={"messages": [ai_msg]}, goto=goto)

    # No ToolMessage yet — first LLM call
    movie_name = state.get("movie_name", "")
    prompt = ENTITY_RESOLVER_PROMPT.format(movie_name=movie_name)
    ai_msg = _model().invoke([SystemMessage(content=prompt)] + messages)
    goto = "entity_resolver_tools" if getattr(ai_msg, "tool_calls", None) else END
    return Command(update={"messages": [ai_msg]}, goto=goto)
