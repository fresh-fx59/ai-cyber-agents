import logging
from typing import Final, override

from semgrep_solution import scan_with_semgrep
from src.commons.model.base_agent import BaseAgent
from src.commons.model.graph_state import GraphState

log: Final = logging.getLogger(__name__)
RESPONSE_FORMAT: Final = ".json"


class ScanFolderAgent(BaseAgent):

    @override
    def private_run(self, state: GraphState) -> GraphState:
        # path to files to scan
        files_path = state["initial_state"]
        #auto - сканирует все файлы проекта, p/python - только питон файлы
        problematic_files = scan_with_semgrep(project_path=files_path, config='auto')
        problematic_files = set([f for f in problematic_files if ".log" not in f])
        log.info("Found {} problem files".format(len(problematic_files)))
        state["problematic_files"] = problematic_files
        return state

AGENT: Final = ScanFolderAgent()

def node(state: GraphState) -> GraphState:
    return AGENT.run(state)
