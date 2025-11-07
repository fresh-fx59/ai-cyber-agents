import logging
from typing import Final, override

from langchain.schema import SystemMessage, HumanMessage

from src.commons.model.base_agent import BaseAgent
from src.commons.model.graph_state import GraphState
from src.commons.util import utils

log: Final = logging.getLogger(__name__)
RESPONSE_FORMAT: Final = ".md"
SYSTEM_PROMPT: Final = f"""
Ты - senior fullstack developer с опытом в области кибербезопасности. 
Твоя обязанность - написать отчет о выполненной работе в формате {RESPONSE_FORMAT}.
Ты получаешь на вход список ошибок и их исправлений в формате:
<имя файла>:<описание ошибки>:<исправленный код>
Т.е. : идет как разделитель.
Укажи в отчете только найденные ошибки в файлах и их исправления.
Ничего не придумывай, иначе меня уволят.
"""

class Summariser(BaseAgent):

    @override
    def private_run(self, state: GraphState) -> GraphState:
        outputs = state["mid_state"]
        print(outputs)
        messages = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=f"""
            Список исправленных ошибок: {outputs}
            """)
        ]
        result = self.llm.invoke(messages).content
        utils.write_str(result, state["track_num"], __name__ + RESPONSE_FORMAT)
        return {"summary": result}

AGENT: Final = Summariser()

def node(state: GraphState) -> GraphState:
    return AGENT.run(state)