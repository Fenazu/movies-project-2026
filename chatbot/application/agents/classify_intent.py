from functools import lru_cache
from typing import Literal, Optional

from pydantic import BaseModel, Field
from langchain_core.messages import SystemMessage, AIMessage
from langgraph.graph import END
from langgraph.types import Command

from chatbot.config import llm
from chatbot.application.prompts import CLASSIFY_INTENT_PROMPT
from chatbot.state import ChatState


class IntentOutput(BaseModel):
    intent: Literal["find_similar", "style_recommendation", "compare_movies", "out_of_scope"]
    movie_name: Optional[str] = Field(None, description="First or only movie title when user referenced a film")
    movie_name_2: Optional[str] = Field(None, description="Second movie title for compare_movies")
    genre_name: Optional[str] = Field(None, description="Genre name (title-cased) when user referenced a genre directly")
    response: Optional[str] = Field(None, description="Message to user when out_of_scope")


@lru_cache(maxsize=1)
def _model():
    return llm().with_structured_output(IntentOutput)


def classify_intent_node(state: ChatState) -> Command:
    messages = [SystemMessage(content=CLASSIFY_INTENT_PROMPT)] + state["messages"]
    result: IntentOutput = _model().invoke(messages)

    if result.intent == "out_of_scope":
        return Command(update={"messages": [AIMessage(content=result.response)]}, goto=END)

    update = {
        "intent": result.intent,
        "movie_name": result.movie_name,
        "movie_name_2": result.movie_name_2,
        "genre_name": result.genre_name,
    }

    if result.genre_name:
        return Command(update=update, goto="style_by_genre")
    elif result.movie_name:
        return Command(update=update, goto="entity_resolver")
    else:
        return Command(update=update, goto=END)


def route_from_start(state: ChatState) -> str:
    if state.get("awaiting_disambiguation"):
        return "entity_resolver"
    return "classify_intent"
