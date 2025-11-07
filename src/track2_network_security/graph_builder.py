import logging
from typing import Final

from langgraph.graph import StateGraph

from src.commons.model.graph_state import GraphState
from . import agent1_network_scan
from . import agent2_action_planner
from . import agent3_action_executor
from . import agent4_validation

log: Final = logging.getLogger(__name__)


def build_graph():
    # Defines a graph of agents
    builder = StateGraph(GraphState)

    # Define nodes
    builder.add_node("initial", initial_node)
    builder.add_node("network_scan", agent1_network_scan.node)
    builder.add_node("action_plan", agent2_action_planner.node)
    builder.add_node("action_executor", agent3_action_executor.node)
    builder.add_node("validation", agent4_validation.node)

    # Define execution flow
    builder.set_entry_point("initial")
    builder.add_edge("initial", "network_scan")
    builder.add_edge("network_scan", "action_plan")
    builder.add_edge("action_plan", "action_executor")
    builder.add_edge("action_executor", "validation")
    builder.set_finish_point("validation")

    graph = builder.compile()
    log.info('\n' + graph.get_graph().draw_ascii())
    return graph


def initial_node(state: GraphState) -> GraphState:
    return state  # crunch to start agents asynchronously
