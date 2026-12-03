import logging

from langgraph.graph import END, StateGraph

from app.agents.nodes import fetch_country, identify_intent, synthesize_answer
from app.agents.state import AgentState

logger = logging.getLogger(__name__)


def should_fetch(state: AgentState) -> str:
    if state.get("error"):
        return "end"
    if not state.get("is_valid"):
        return "end"
    if not state.get("country"):
        return "end"
    return "fetch_country"


def should_synthesize(state: AgentState) -> str:
    if state.get("error"):
        return "end"
    if not state.get("country_data"):
        return "end"
    return "synthesize_answer"


def build_graph() -> StateGraph:
    workflow = StateGraph(AgentState)

    workflow.add_node("identify_intent", identify_intent)
    workflow.add_node("fetch_country", fetch_country)
    workflow.add_node("synthesize_answer", synthesize_answer)

    workflow.set_entry_point("identify_intent")

    workflow.add_conditional_edges(
        "identify_intent",
        should_fetch,
        {
            "fetch_country": "fetch_country",
            "end": END,
        },
    )

    workflow.add_conditional_edges(
        "fetch_country",
        should_synthesize,
        {
            "synthesize_answer": "synthesize_answer",
            "end": END,
        },
    )

    workflow.add_edge("synthesize_answer", END)

    return workflow


def compile_graph():
    workflow = build_graph()
    return workflow.compile()


agent = compile_graph()
