import logging
from typing import Final, override

from semgrep_solution import scan_file
from src.commons.model.base_agent import BaseAgent
from src.commons.model.graph_state import GraphState

log: Final = logging.getLogger(__name__)

class ScanFileAgent(BaseAgent):

    @override
    def private_run(self, state: GraphState) -> GraphState:
        problem_files = state["problematic_files"]
        current_file = state["current_file"]
        if current_file is None:
            if len(problem_files) == 0:
                state["summary"] = "Job is done"
                return state
            new_problem_file = problem_files.pop()
            current_file = new_problem_file

        log.info(f"Search problems in file {current_file}")
        current_problem = scan_file(current_file)
        if current_problem is None:
            if len(problem_files) == 0:
                state["summary"] = "Job is done"
                return state
            new_problem_file = problem_files.pop()
            current_file = new_problem_file
            current_problem = scan_file(state["current_file"])
            state["current_problem"] = current_problem
            state["current_file"] = current_file
            return state

        state["current_problem"] = current_problem
        state["current_file"] = current_file
        return state

AGENT: Final = ScanFileAgent()

def node(state: GraphState) -> GraphState:
    return AGENT.run(state)
