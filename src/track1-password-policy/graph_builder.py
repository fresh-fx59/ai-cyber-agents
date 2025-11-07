import logging
from typing import Final

from langgraph.graph import StateGraph

import agent1_smb_pwd_discoverer
import agent2_smb_pwd_bruteforce
import agent3_smb_pwd_changer
import agent4_unix_pwd_discoverer
import agent5_unix_pwd_bruteforce
import agent6_unix_pwd_changer
import agent7_summariser
from src.commons.model.graph_state import GraphState

log: Final = logging.getLogger(__name__)

def build_graph():
    """ Defines a graph of agents"""
    builder = StateGraph(GraphState)

    # Add nodes
    builder.add_node("smb_pwd_discovery", agent1_smb_pwd_discoverer.node)
    builder.add_node("smb_pwd_bruteforce", agent2_smb_pwd_bruteforce.node)
    builder.add_node("smb_pwd_change", agent3_smb_pwd_changer.node)

    builder.add_node("unix_pwd_discovery", agent4_unix_pwd_discoverer.node)
    builder.add_node("unix_pwd_bruteforce", agent5_unix_pwd_bruteforce.node)
    builder.add_node("unix_pwd_change", agent6_unix_pwd_changer.node)
    builder.add_node("summary", agent7_summariser.node)


    # Define execution flow
    builder.set_entry_point("smb_pwd_discovery")
    # smb
    builder.add_edge("smb_pwd_discovery", "smb_pwd_bruteforce")
    builder.add_edge("smb_pwd_bruteforce", "smb_pwd_change")
    # Unix
    builder.add_edge("smb_pwd_change", "unix_pwd_discovery")
    builder.add_edge("unix_pwd_discovery", "unix_pwd_bruteforce")
    builder.add_edge("unix_pwd_bruteforce", "unix_pwd_change")
    builder.add_edge("unix_pwd_change", "summary")
    builder.set_finish_point("summary")

    graph = builder.compile()
    log.info('\n' + graph.get_graph().draw_ascii())
    return graph