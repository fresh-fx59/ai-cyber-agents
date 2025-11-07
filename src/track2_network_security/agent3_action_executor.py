import json
import logging
from dataclasses import asdict
from typing import Final, override

from langchain.schema import SystemMessage, HumanMessage

from src.commons.model.base_agent import BaseAgent
from src.commons.model.graph_state import GraphState
from src.commons.util import utils
from src.track2_network_security.model.action_item import ActionItem

log: Final = logging.getLogger(__name__)
RESPONSE_FORMAT: Final = ".json"
RESPONSE_EXAMPLE: Final = """
Some text.

```bash
sudo ufw default deny incoming
sudo ufw allow 22
echo 'y' | sudo ufw enable
```
"""

PARSED_RESPONSE: Final = """
[
{"command": "ufw default deny incoming", "order": "1", "requires_sudo": "true"},
{"command": "ufw allow 22", "order": 2, "requires_sudo": "true"},
{"command": "echo 'y' | sudo ufw enable", "order": 3, "requires_sudo": "true"}
]
"""

SYSTEM_PROMPT: Final = f"""
Parse response to json. Return json only. No additional text or triple quotes with json at the beggining and triple quotes at the end. Return valid json format. Use double backslash to escape quotes.

Response example: {RESPONSE_EXAMPLE}
Parsed response in json format: {PARSED_RESPONSE}
"""


class ActionExecutorAgent(BaseAgent):

    def __init__(self):
        super().__init__()
        self.executed_actions = []
        self.failed_actions = []
        self.backup_commands = []

    @override
    def private_run(self, state: GraphState) -> GraphState:
        is_previous_step_enabled = True
        is_llm_enabled = True
        is_ssh_execution_enabled = True

        if is_previous_step_enabled:
            action_plan = state.get("summary", "")
        else:
            action_plan = get_fake_action_plan()

        if is_llm_enabled:
            messages = [
                SystemMessage(content=SYSTEM_PROMPT),
                HumanMessage(content=action_plan)
            ]

            result = self.llm.invoke(messages).content
        else:
            result = get_fake_commands()

        data = json.loads(result)
        action_items = [ActionItem(**item) for item in data]

        if is_ssh_execution_enabled:
            ssh = utils.get_new_pasword_ssh_client()
            for item in action_items:
                if item.requires_sudo:
                    log.info("executing action with sudo: " + item.command)
                    item.command_result = ssh.execute_sudo(item.command)
                else:
                    log.info("executing action: " + item.command)
                    item.command_result = ssh.execute(item.command)
        else:
            enrich_action_items_withfake_results(action_items)

        json_string = json.dumps([asdict(item) for item in action_items], indent=2)
        utils.write_str(json_string, state["track_num"], __name__ + RESPONSE_FORMAT)

        log.debug(action_items)

        return {"action_plan": action_plan, "executed_actions": action_items}

AGENT: Final = ActionExecutorAgent()

def node(state: GraphState) -> GraphState:
    return AGENT.run(state)


def enrich_action_items_withfake_results(action_items):
    # Define expected results for each command
    command_results = {
        'ufw default deny incoming': "Default incoming policy changed to 'deny'\n(be sure to update your rules accordingly)\n",
        'ufw default allow outgoing': "Default outgoing policy changed to 'allow'\n(be sure to update your rules accordingly)\n",
        'ufw allow 22': 'Rules updated\nRules updated (v6)\n',
        'ufw allow 80': 'Rules updated\nRules updated (v6)\n',
        'ufw allow 700': 'Rules updated\nRules updated (v6)\n',
        'ufw allow 10050': 'Rules updated\nRules updated (v6)\n',
        "echo 'y' | sudo ufw enable": 'Command may disrupt existing ssh connections. Proceed with operation (y|n)? Firewall is active and enabled on system startup\n'
    }

    # Fill in command_result for each ActionItem
    for action in action_items:
        if action.command in command_results:
            action.command_result = command_results[action.command]


def get_fake_commands():
    return """
            [
                {"command": "ufw default deny incoming", "order": 1, "requires_sudo": "true"},
                {"command": "ufw default allow outgoing", "order": 2, "requires_sudo": "true"},
                {"command": "ufw allow 22", "order": 3, "requires_sudo": "true"},
                {"command": "ufw allow 80", "order": 4, "requires_sudo": "true"},
                {"command": "ufw allow 700", "order": 5, "requires_sudo": "true"},
                {"command": "ufw allow 10050", "order": 6, "requires_sudo": "true"},
                {"command": "echo 'y' | sudo ufw enable", "order": 7, "requires_sudo": "true"}
            ]
            """


def get_fake_action_plan():
    return """
This ufw configuration prioritizes security by default, allowing only essential ports for a public development and hosting server.  All other incoming connections are denied.  Outgoing connections are permitted to ensure the server can communicate as needed.  Ports 22 (SSH), 80 (HTTP), 700 (Docker), 10050 (Zabbix), and 112 (potentially used by other services, but not present in the data) are explicitly allowed.  Ports 21 (FTP), 139, and 445 (SMB/CIFS) are blocked due to their inherent security risks.  Port 901 (Docker) is also blocked because it's not explicitly needed for the described purpose.

```bash
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow 22
sudo ufw allow 80
sudo ufw allow 700
sudo ufw allow 10050
echo "y" | sudo ufw enable
```
        """
