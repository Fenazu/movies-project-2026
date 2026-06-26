from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode, tools_condition

from chatbot.state import ChatState
from chatbot.application.agents.classify_intent import classify_intent_node, route_from_start
from chatbot.application.agents.entity_resolver import entity_resolver_node, ENTITY_RESOLVER_TOOLS
from chatbot.application.agents.disambiguate import disambiguate_node
from chatbot.application.agents.recommend import recommend_node, RECOMMEND_TOOLS
from chatbot.application.agents.style import style_node, STYLE_TOOLS
from chatbot.application.agents.style_by_genre import style_by_genre_node, STYLE_BY_GENRE_TOOLS
from chatbot.application.agents.compare import compare_node, COMPARE_TOOLS


def build_graph():
    graph = StateGraph(ChatState)

    # --- nodes ---
    graph.add_node("classify_intent", classify_intent_node)

    graph.add_node("entity_resolver", entity_resolver_node)
    graph.add_node("entity_resolver_tools", ToolNode(ENTITY_RESOLVER_TOOLS))
    graph.add_node("disambiguate", disambiguate_node)

    graph.add_node("style_by_genre", style_by_genre_node)
    graph.add_node("style_by_genre_tools", ToolNode(STYLE_BY_GENRE_TOOLS))

    graph.add_node("recommend", recommend_node)
    graph.add_node("recommend_tools", ToolNode(RECOMMEND_TOOLS))

    graph.add_node("style", style_node)
    graph.add_node("style_tools", ToolNode(STYLE_TOOLS))

    graph.add_node("compare", compare_node)
    graph.add_node("compare_tools", ToolNode(COMPARE_TOOLS))

    # --- edges ---
    graph.add_conditional_edges(START, route_from_start)

    graph.add_edge("entity_resolver_tools", "entity_resolver")
    graph.add_edge("disambiguate", END)

    graph.add_conditional_edges("style_by_genre", tools_condition, {
        "tools": "style_by_genre_tools",
        END: END,
    })
    graph.add_edge("style_by_genre_tools", "style_by_genre")

    graph.add_conditional_edges("recommend", tools_condition, {
        "tools": "recommend_tools",
        END: END,
    })
    graph.add_edge("recommend_tools", "recommend")

    graph.add_conditional_edges("style", tools_condition, {
        "tools": "style_tools",
        END: END,
    })
    graph.add_edge("style_tools", "style")

    graph.add_conditional_edges("compare", tools_condition, {
        "tools": "compare_tools",
        END: END,
    })
    graph.add_edge("compare_tools", "compare")

    return graph.compile()
