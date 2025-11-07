import logging
from abc import ABC
from typing import Final

from src.commons.model.graph_state import GraphState
from src.commons.util import utils

log: Final = logging.getLogger(__name__)

class BaseAgent(ABC):

    def __init__(self):
        self.llm = utils.get_threadsafe_llm()

    @utils.log_execution_time
    def run(self, state: GraphState) -> GraphState:
        try:
            return self.private_run(state)
        except Exception as e:
            log.exception(f"Exception occurred: {e}")
            return {"exception_msg": str(e)}

    def private_run(self, state: GraphState) -> GraphState: ...
