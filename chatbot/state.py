from typing import Annotated, Optional
from typing_extensions import TypedDict
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage


class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    intent: Optional[str]
    entity_id: Optional[str]
    entity_id_2: Optional[str]
    movie_name: Optional[str]
    movie_name_2: Optional[str]
    genre_name: Optional[str]
    awaiting_disambiguation: Optional[bool]
