from dotenv import load_dotenv

load_dotenv()

from langchain_core.messages import HumanMessage
from chatbot import build_graph


def main():
    graph = build_graph()
    print("Starting up...", end="", flush=True)
    from chatbot.data import bigquery_client as bq
    bq.get_client()  # establishes connection
    bq.get_client().query("SELECT 1").result()  # warms up BigQuery slot allocation
    print(" ready.\n")
    print("Chatbot ready. Type 'quit' to exit.\n")

    history = []

    while True:
        user_input = input("You: ").strip()
        if user_input.lower() in ("quit", "exit", "q"):
            break
        if not user_input:
            continue

        history.append(HumanMessage(content=user_input))

        print("Assistant: ", end="", flush=True)
        result = graph.invoke({"messages": history})

        ai_message = result["messages"][-1]
        print(ai_message.content)
        print()

        history = result["messages"]


if __name__ == "__main__":
    main()
