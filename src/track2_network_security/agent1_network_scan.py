import logging
from typing import Final, override

from langchain.schema import SystemMessage, HumanMessage

from src.commons.model.base_agent import BaseAgent
from src.commons.model.graph_state import GraphState
from src.commons.util import utils

log: Final = logging.getLogger(__name__)
RESPONSE_FORMAT: Final = ".json"
SYSTEM_PROMPT: Final = f"""
You are the NetScan Agent. You are given outputs of Linux networking commands. 
Analyze them to produce a JSON network inventory: ss output, lsof output, iptables output, iptables-save output, nft output, ip route output and anomalies. 
Do not invent data — use only what is in the provided command outputs.
If answer will be displeased by our coworkers, we will be fired.

Return only valid {RESPONSE_FORMAT}
The entire response must be a single JSON object, no other text or explanation.
Respond only with a JSON object.
"""

class NetworkScanAgent(BaseAgent):

    @override
    def private_run(self, state: GraphState) -> GraphState:
        is_ssh_available = True

        if is_ssh_available:
            ssh = utils.get_new_pasword_ssh_client()
            ss_response = ssh.execute("ss -tulpen")
            iproute_response = ssh.execute("ip route")
            iptables_response = ssh.execute_sudo("iptables -L -n -v")
            nft_response = ssh.execute_sudo("nft list ruleset")
            iptables_save_response = ssh.execute_sudo("iptables-save")
            lsof_response = ssh.execute_sudo("lsof -i -P")
        else:
            with open('src/resources/agent1_command_output/ss.txt', 'r') as file: ss_response = file.read()
            with open('src/resources/agent1_command_output/ip-route.txt', 'r') as file: iproute_response = file.read()
            with open('src/resources/agent1_command_output/iptables.txt', 'r') as file: iptables_response = file.read()
            with open('src/resources/agent1_command_output/nft.txt', 'r') as file: nft_response = file.read()
            with open('src/resources/agent1_command_output/iptables-save.txt', 'r') as file: iptables_save_response = file.read()
            with open('src/resources/agent1_command_output/lsof.txt', 'r') as file: lsof_response = file.read()

        messages = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=f"""
                        Here are the command outputs:
                        ss -tulpen: {ss_response}
                        ip route: {iproute_response}
                        sudo iptables -L -n -v: {iptables_response}
                        sudo nft list ruleset: {nft_response}
                        sudo iptables-save: {iptables_save_response}
                        sudo lsof -i -P: {lsof_response}
                        """)
        ]

        result = self.llm.invoke(messages).content

        utils.write_str(result, state["track_num"], __name__ + RESPONSE_FORMAT)
        outputs = list(state.get("agent_outputs", []))
        outputs.append(result)

        return {"agent_outputs": outputs}

AGENT: Final = NetworkScanAgent()

def node(state: GraphState) -> GraphState:
    return AGENT.run(state)
