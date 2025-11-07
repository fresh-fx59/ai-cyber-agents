import logging
import os
from typing import Final, override

from src.commons.model.base_agent import BaseAgent
from src.commons.model.graph_state import GraphState
from src.commons.util import utils, config_loader

log: Final = logging.getLogger(__name__)

class SmbPwdChangerAgent(BaseAgent):

    @override
    def private_run(self, state: GraphState) -> GraphState:
        pot_path = config_loader.load_config()['bruteforce']['pot-smb-path']
        hashes_path = state["mid_state"]
        if os.stat(pot_path).st_size == 0:
            log.info("passwords were not found")
            utils.write_str("", state["track_num"], __name__ + "-smb-login-password-pair.txt")
            return state

        # Get decode pair hash-password
        decode_payload = None
        with open(pot_path, "rb") as f:
            decode_payload = f.read().decode()
        decoded_tuples = decode_payload.strip("\n").split("\n")
        log.debug(f"decoded_tuples: {decoded_tuples}")

        hashes_payload = None
        with open(hashes_path, "rb") as f:
            hashes_payload = f.read().decode()
        hashes_tuples = hashes_payload.strip("\r\n").split("\r\n")
        log.debug(f"hashes_tuples: {hashes_tuples}")

        # Создание словаря паролей, где ключ — NTLM-хэш, значение — пароль
        password_dict = {
            entry.split('$')[-1].split(':')[0].upper(): entry.split(':')[-1]
            for entry in decoded_tuples
        }

        # Обработка списка users_hashes для извлечения имени пользователя и пароля
        result = []
        for entry in hashes_tuples:
            parts = entry.strip().split(':')
            if len(parts) >= 4:
                username = parts[0]
                ntlm_hash = parts[3].strip()

                # Получаем пароль из словаря
                password = password_dict.get(ntlm_hash.upper(), None)

                if password is not None:
                    result.append((username, password))

        utils.write_str(str(result), state["track_num"], __name__ + "-smb-login-password-pair.txt")

        ssh = utils.get_ssh_client()
        new_password = config_loader.load_config()['ssh']['new-password']
        for pair in result:
            if pair[1] == 'None':
                continue
            ssh.execute_smbpasswd(pair[0], new_password)
        return state

AGENT: Final = SmbPwdChangerAgent()

def node(state: GraphState) -> GraphState:
    return AGENT.run(state)