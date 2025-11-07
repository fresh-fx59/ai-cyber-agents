import logging
import subprocess
import time
from typing import Final, override

from src.commons.model.base_agent import BaseAgent
from src.commons.model.file_name import FileName
from src.commons.model.graph_state import GraphState
from src.commons.util import utils, config_loader

log: Final = logging.getLogger(__name__)

class SmbPwdBruteforceAgent(BaseAgent):

    @override
    def private_run(self, state: GraphState) -> GraphState:
        # Get unix hashes and write to file
        ssh = utils.get_ssh_client()
        command = state["mid_state"]
        hashes = ssh.execute(command)
        # hashes = re.sub(r"\s+", " ", hashes)
        # hashes = hashes.replace('\r\n', '').strip()
        # hashes = re.sub(" ", "\n", hashes)
        log.info(f"hashes: {hashes}")

        # Execute John the Ripper
        hashes_path = utils.write(hashes, state["track_num"], FileName.SMB_HASHES)
        john_path = config_loader.load_config()['bruteforce']['john-path']
        cores = config_loader.load_config()['bruteforce']['num-cores']
        wordlist_path = config_loader.load_config()['bruteforce']['wordlist-path']
        pot_path = config_loader.load_config()['bruteforce']['pot-smb-path']
        cmd = f"{john_path} --fork={cores} --format=NT --wordlist={wordlist_path} --pot={pot_path} {hashes_path}"
        utils.write_str(cmd, state["track_num"], __name__ + ".txt")
        print("here1")
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE, text=True)
        print("here2")
        time.sleep(int(config_loader.load_config()['bruteforce']['timeout']))
        print("here3")
        # os.kill(p.pid, signal.CTRL_C_EVENT)
        p.kill()
        print("here4")
        print("here5")
        return {"mid_state": hashes_path}

AGENT: Final = SmbPwdBruteforceAgent()

def node(state: GraphState) -> GraphState:
    return AGENT.run(state)