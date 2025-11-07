import logging
from typing import Final

from langgraph.graph import StateGraph

import agent1_scan_folders
import agent2_scan_file
import agent3_search_solution
import agent4_summariser
from src.commons.model.graph_state import GraphState

log: Final = logging.getLogger(__name__)

def build_graph():
    """ Defines a graph of agents"""
    builder = StateGraph(GraphState)

    builder.add_node("scan_folders_agent", agent1_scan_folders.node)
    builder.add_node("scan_file_agent", agent2_scan_file.node)
    builder.add_node("solution_agent", agent3_search_solution.node)
    builder.add_node("summary", agent4_summariser.node)

    # execution flow
    builder.set_entry_point("scan_folders_agent")
    builder.add_edge("scan_folders_agent", "scan_file_agent")
    builder.add_conditional_edges("scan_file_agent", after_scan_file)
    builder.add_edge("solution_agent", "scan_file_agent")
    builder.set_finish_point("summary")
    graph = builder.compile()
    log.info('\n' + graph.get_graph().draw_ascii())
    return graph

def after_scan_file(state: GraphState):
    if state["summary"] is None:
        return "solution_agent"
    else:
        return "summary"