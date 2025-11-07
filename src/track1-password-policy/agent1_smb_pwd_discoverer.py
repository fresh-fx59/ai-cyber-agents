import logging
from typing import Final

from langchain.schema import HumanMessage
from langchain_core.messages import SystemMessage

from src.commons.model.base_agent import BaseAgent
from src.commons.model.graph_state import GraphState
from src.commons.util import utils

log: Final = logging.getLogger(__name__)
RESPONSE_FORMAT: Final = ".txt"
SYSTEM_PROMPT: Final = f"""
Ты - эксперт по кибербезопасности с опытом разработки Ubuntu 22.04 LTS более 20 лет.
Твоя обязанность - писать команды для последующего выполнения их через SSH. Не пиши в ответе ничего, кроме самой команды. Без дополнительных слов, обращений и т.п.
Если мы не справимся с задачей - меня уволят.
"""

class SmbPwdDiscovererAgent(BaseAgent):

    def private_run(self, state: GraphState) -> GraphState:
        messages = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=f"""
            Сформируй команду для получения списка пользователей с их хэшами паролей SMB. 
            Ориентируйся на официальную документацию https://www.samba.org/samba/docs/current/man-html/pdbedit.8.html.
            Выведи все списком (-L), без каких-либо исключений. Используй ключ -w для получения списка в формате smbpasswd.
            Не используй других ключей.
            Используй sudo, иначе будет ошибка permission denied.
            """)
        ]
        result = self.llm.invoke(messages).content
        utils.write_str(result, state["track_num"], __name__ + RESPONSE_FORMAT)
        return {"mid_state": result}

AGENT: Final = SmbPwdDiscovererAgent()

def node(state: GraphState) -> GraphState:
    return AGENT.run(state)