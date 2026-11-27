from typing import TypedDict, Annotated
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage
from complaint_extractor import extract_complaint
from resolve_agent import ask_resolveai
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from dotenv import  load_dotenv

class ResolveState(TypedDict):
    complaint: str
    order_id: int | None
    issue_type: str | None
    answer: str | None
    messages: Annotated[list[BaseMessage], add_messages]

def extract_node(state: ResolveState) -> dict:
    complaint = state['complaint']

    result = extract_complaint(complaint)

    return {"order_id":result.order_id,"issue_type":result.issue_type}

def route_complaint(state: ResolveState) -> str:
    if (state["order_id"] != None):
        return "agent"
    elif (state["order_id"] == None):
        return "missing_id"

def missing_id_node(state: ResolveState) -> dict:
    answer = "Please provide your order ID so I can check your complaint."
    return {"answer":answer}

def agent_node(state: ResolveState) -> dict:
    order_id = state["order_id"]
    complaint = state["complaint"]

    answer = ask_resolveai(f"{complaint} for order number {order_id}")
    return {"answer":answer}

graph = StateGraph(ResolveState)

graph.add_node("extracter",extract_node)

graph.add_node("misser",missing_id_node)
graph.add_node("agentic",agent_node)

graph.add_edge(START,"extracter")

graph.add_conditional_edges(
    "extracter",
    route_complaint,

    {
        "agent":"agentic",
        "missing_id":"misser"
    }
)

graph.add_edge("agentic",END)
graph.add_edge("misser",END)

app = graph.compile(checkpointer=InMemorySaver())

if __name__ == "__main__":

    config = {"configurable": {"thread_id": "test_missing_id"}}

    result = app.invoke(
        {
            "complaint": "My laptop hasn't arrived. Can you check its status?",
            "order_id": None,
            "issue_type": None,
            "answer": None,
            "messages": []
        },
        config=config
    )

    print("Order ID:", result["order_id"])
    print("Issue type:", result["issue_type"])
    print("Answer:", result["answer"])

