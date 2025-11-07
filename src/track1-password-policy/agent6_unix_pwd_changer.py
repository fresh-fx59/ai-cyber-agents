import logging
from typing import Final, override

from src.commons.model.base_agent import BaseAgent
from src.commons.model.graph_state import GraphState
from src.commons.util import utils, config_loader

log: Final = logging.getLogger(__name__)

class UnixPwdChangerAgent(BaseAgent):

    @override
    def private_run(self, state: GraphState) -> GraphState:
        pot_path = config_loader.load_config()['bruteforce']['pot-unix-path']
        hashes_path = state["mid_state"]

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

        if len(decoded_tuples) == 0 or ":" not in decoded_tuples[0]:
            utils.write_str("", state["track_num"], __name__ + "-unix-login-password-pair.txt")
            return state
        password_dict = {item.split(':')[0]: item.split(':')[1] for item in decoded_tuples}

        # Объединение пользователей и паролей
        result = {}
        for user_hash_pair in hashes_tuples:
            # Разделяем каждый элемент на username и hash
            username, hash_value = user_hash_pair.split(':')

            # Используем словарь для поиска пароля по hash
            result[username] = password_dict.get(hash_value)
        utils.write_str(str(result), state["track_num"], __name__ + "-unix-login-password-pair.txt")

        ssh = utils.get_ssh_client()
        config_login = config_loader.load_config()['ssh']['username']
        new_password = config_loader.load_config()['ssh']['new-password']
        for username, password_value in result.items():
            if config_login == username:
                continue
            print(password_value)
            if password_value is None:
                continue
            ssh.execute_passwd(username, new_password)

        if result[config_login] is not None:
            ssh.execute_passwd(config_login, new_password)

        return state

AGENT: Final = UnixPwdChangerAgent()

def node(state: GraphState) -> GraphState:
    return AGENT.run(state)