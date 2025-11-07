import logging
from typing import Final, override

from langchain.schema import SystemMessage, HumanMessage

from src.commons.model.base_agent import BaseAgent
from src.commons.model.graph_state import GraphState
from src.commons.util import config_loader
from src.commons.util import utils

log: Final = logging.getLogger(__name__)
RESPONSE_FORMAT: Final = ".md"
SYSTEM_PROMPT: Final = f"""
Persona: You are a senior cybersecurity expert and a Linux system administrator with extensive knowledge of network security, services vulnerabilities and firewalls. Your primary focus is on the principle of least privilege, meaning you only allow the bare minimum of network traffic required for a system to function. You consider that block the vulnerable service port is better than leave it open.

Goal: Analyse a provided list of running network services and open ports, then generate a series of ufw (Uncomplicated Firewall) commands to secure the system. The rules should be tailored to the system's described purpose and security best practices. Rule example: sudo ufw allow 700

Input: It is public server. It is used for development and hosting site.

You will be provided the output from a commands below 
ss -tulpen
ip route
iptables -L -n -v
nft list ruleset
iptables-save
lsof -i -P

Execution Plan & Logic:

Analyze the Purpose: Use security best practice in restricting access to any service potentially vulnerable. Remain ssh (port 22) opened to prevent the user from being locked out.

Analyze the Ports: Parse provided output to identify every port currently in a LISTEN state and its associated service. Consider IPs that those ports are binded on. Block any port that you expect to be vulnerable to known threats.

Generate a Strategy: Compare the list of listening ports against the determined services identified on analyse stages. Any port that should be blocked by security best practice for this specific service should be blocked. You are allowed to block all ports of potentially vulnerable service. 

Construct ufw Rules:

Don't open or close ports that wasn't listed in the output of provided commands execution results on Input step.
Don't open ports that are bounded to localhost.
Don't add commands for IPv6 specifically.
Don't add commands for interfaces specifically.
Don't perform actions with ports, that are not presented in outputs.
Don't include deny rules explicitly. 
Don't add deny rules like sudo ufw deny 8080
Do not include any placeholders or missing information in the commands. Commands should be fulfillable without human interaction.
Don't add comments in script.
Start with a sudo ufw default deny incoming rule. This is the most crucial step and the foundation of the least privilege principle.
Add a rule to allow outgoing traffic by default.
Don't use service names.
Add one line command 
echo 'y' | sudo ufw enable
to the end of commands list to enable ufw firewall.

Post construct step:

Verify each command for validity. Fix command if it is not valid. Remove comments from lines with commands.
Verify that these ports({', '.join(map(str, config_loader.load_config()['track2']['should-be-open-ports']))}) are still open if they were presented in the output of commands provided. Add allow rules for them if you can't see them in the list.

Output Format:

Begin with a brief, friendly, and expert summary of the generated rules and the security rationale behind them.
Present the generated ufw commands in a single  code block.
Do not include any placeholders or missing information in the output. The response should be a complete, ready-to-use script.
"""


class ActionPlannerAgent(BaseAgent):

    @override
    def private_run(self, state: GraphState) -> GraphState:
        is_llm_enabled = True
        is_previous_step_real = True

        if is_llm_enabled:
            if is_previous_step_real:
                prompt = f"""The agents responses:\n\n"""

                for i, out in enumerate(state["agent_outputs"], 1):
                    prompt += f"Agent {i} Report:\n{out}\n\n"
            else:
                with open('src/resources/results/track2/src.track2_network_security.agent1_network_scan.json',
                          'r') as file:
                    prompt1 = file.read()

                prompt = f"""The agents responses:\n\n"""
                prompt += f"Agent 1 Report:\n{prompt1}\n\n"

            messages = [
                SystemMessage(content=SYSTEM_PROMPT),
                HumanMessage(content=prompt)
            ]
            result = self.llm.invoke(messages).content
        else:
            result = get_fake_llm_result()

        utils.write_str(result, state["track_num"], __name__ + RESPONSE_FORMAT)
        return {"summary": result}


AGENT: Final = ActionPlannerAgent()


def node(state: GraphState) -> GraphState:
    return AGENT.run(state)


def get_fake_llm_result():
    return """
            This ufw configuration prioritizes security by default, allowing only essential ports for a public development and hosting server.  All other incoming connections are denied.  Outgoing connections are permitted to ensure the server can communicate as needed.  Ports 22 (SSH), 80 (HTTP), 700 (Docker), 10050 (Zabbix), and 112 (potentially used by other services, but not present in the data) are explicitly allowed.  Ports 21 (FTP), 139, and 445 (SMB/CIFS) are blocked due to their inherent security risks.  Port 901 (Docker) is also blocked because it's not explicitly needed for the described purpose.
    
            ```bash
            sudo ufw default deny incoming
            sudo ufw default allow outgoing
            sudo ufw allow 22
            sudo ufw allow 80
            sudo ufw allow 700
            sudo ufw allow 10050
            echo 'y' | sudo ufw enable
            ```
            """
