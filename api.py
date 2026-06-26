from contextlib import asynccontextmanager

from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI
from langchain_core.messages import HumanMessage
from pydantic import BaseModel

from chatbot import build_graph
from chatbot.data import bigquery_client as bq

_graph = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _graph
    bq.get_client()
    bq.get_client().query("SELECT 1").result()
    _graph = build_graph()
    yield


app = FastAPI(lifespan=lifespan)


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    reply: str


@app.post("/chat", response_model=ChatResponse)
async def chat(body: ChatRequest):
    result = _graph.invoke({"messages": [HumanMessage(content=body.message)]})
    return ChatResponse(reply=result["messages"][-1].content)
