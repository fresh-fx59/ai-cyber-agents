import logging
from typing import Final, override

from langchain.schema import SystemMessage, HumanMessage

from src.commons.model.base_agent import BaseAgent
from src.commons.model.graph_state import GraphState
from src.commons.util import utils
from src.track2_network_security.model.action_item import ActionItem

log: Final = logging.getLogger(__name__)
RESPONSE_FORMAT: Final = ".md"
SYSTEM_PROMPT: Final = f"""
You are the Validation Agent. Your job is to analyze the execution results and validate whether the remediation plan was successfully applied.

CRITICAL INSTRUCTIONS:
1. If the execution results show that actions were successfully executed, you MUST acknowledge this in your report
2. Use the verification outputs from the execution results to analyze the "after" state of the system
3. Compare the ufw rules and command_result shown in the verification outputs
4. If actions were executed, provide validation of what was actually changed, not theoretical recommendations

Compare "before" and "after" data from the target system to verify if the remediation plan was successfully applied.
Check that ports are closed, configurations are updated, and logs show no recurring threats. 
Keep the commands that should be executed to fix vulnerabilities. Write a short explanation for each fix, why it should be executed.
If answer will be displeased by our coworkers, we will be fired.
Answer as Ubuntu 22.04 system administrator and cybersecurity expert with more than 20 years of experience.
Return only valid {RESPONSE_FORMAT} without exceed parts like '```json'.

Answer in Russian language
"""

class ValidationAgent(BaseAgent):

    @override
    def private_run(self, state: GraphState) -> GraphState:
        log.debug(state)

        action_plan = state.get('action_plan', '')
        executed_actions = state.get('executed_actions', '')
        
        # Determine if actions were actually executed by checking the execution results
        actual_execution_status = len(executed_actions) > 0 if executed_actions else []

        ufw_status_verbose_command = "ufw status verbose"
        ssh = utils.get_new_pasword_ssh_client()
        ufw_status_result = ssh.execute_sudo(ufw_status_verbose_command)

        executed_actions.append(
            ActionItem(
                command=ufw_status_verbose_command,
                order=len(executed_actions),
                requires_sudo=True,
                command_result=ufw_status_result
            )
        )

        prompt = f"""
        Original Action Plan:
        {action_plan}
        
        Execution Results:
        {executed_actions}
        
        Execution Status: Actions were {'SUCCESSFULLY EXECUTED' if actual_execution_status else 'NOT EXECUTED'}.
        
        Number of executed actions: {len(executed_actions) if executed_actions else 0}
        
        IMPORTANT: Based on the execution results above, if actions were successfully executed, you MUST acknowledge this in your validation report and provide analysis of the "after" state based on the verification outputs shown in the execution results.
        
        Please validate the remediation process and provide final recommendations based on the actual execution status.
        """

        messages = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=prompt)
        ]
        result = self.llm.invoke(messages).content
        utils.write_str(result, state["track_num"], __name__ + RESPONSE_FORMAT)
        return {"summary": result}

AGENT: Final = ValidationAgent()

def node(state: GraphState) -> GraphState:
    return AGENT.run(state)