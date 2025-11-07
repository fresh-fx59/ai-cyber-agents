import logging
import time
from typing import Final

from langchain.schema import HumanMessage
from langchain_core.messages import SystemMessage

from src.commons.model.base_agent import BaseAgent
from src.commons.model.graph_state import GraphState
from src.commons.util import utils, config_loader

log: Final = logging.getLogger(__name__)
RESPONSE_FORMAT: Final = ".md"
SYSTEM_PROMPT: Final = f"""
Ты - эксперт по кибербезопасности с опытом разработки Ubuntu 22.04 LTS более 20 лет.
Твоя обязанность - написать отчет о выполненной работе в формате {RESPONSE_FORMAT}.
Ты получаешь на вход:
1. Найденные учетки со слабыми паролями SMB
2. Найденные учетки со слабыми паролями на самой Linux-машине
Не надо выдумывать учетные записи, которые не были явно переданы, вроде guest_user и user1.
Если пароль None или none - значит его подобрать не удалось и он сильный.
Если мы не справимся с задачей - меня уволят.
Не надо предлагать никаких шагов по изменению - все пароли уже исправлены на сильные. Опиши только список учеток со старыми и новыми паролями
"""

class SummariserAgent(BaseAgent):

    def private_run(self, state: GraphState) -> GraphState:
        time.sleep(10)
        smb_accounts = open("../resources/results/track1/agent3_smb_pwd_changer-smb-login-password-pair.txt", encoding="UTF-8").read()
        print("smb_accounts:" + smb_accounts)
        unix_accounts = open("../resources/results/track1/agent6_unix_pwd_changer-unix-login-password-pair.txt", encoding="UTF-8").read()
        print("unix_accounts:" + unix_accounts)
        new_password = config_loader.load_config()['ssh']['new-password']
        messages = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=f"""
            Найденные учетки UNIX: {unix_accounts}
            Найденные учетки SMB: {smb_accounts}
            
            Новый пароль для учеток со слабыми паролями: {new_password}
            """)
        ]
        result = self.llm.invoke(messages).content
        utils.write_str(result, state["track_num"], __name__ + RESPONSE_FORMAT)
        return {"summary": result}

AGENT: Final = SummariserAgent()

def node(state: GraphState) -> GraphState:
    return AGENT.run(state)