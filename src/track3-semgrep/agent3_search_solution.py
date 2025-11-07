import logging
from typing import Final, override

from langchain.schema import SystemMessage, HumanMessage

import file_utils
from src.commons.model.base_agent import BaseAgent
from src.commons.model.graph_state import GraphState
from src.commons.util import utils

log: Final = logging.getLogger(__name__)
RESPONSE_FORMAT: Final = ".txt"
SYSTEM_PROMPT: Final = f"""
Role: You are senior fullstack developer, an expert in Python code security. Your task is to identify and eliminate vulnerabilities related to code injection, deserialization, and other common threats, strictly adhering to the specified rules.
"""

class SearchSolution(BaseAgent):

    @override
    def private_run(self, state: GraphState) -> GraphState:
        #Описание всех проблем которые есть в файле
        current_problem = state["current_problem"]
        log.info(f"Searching solution for file {state["current_file"]} on ix from {current_problem["start_line"]} to {current_problem["end_line"]}")
        #делаем поиск проблемной строки кода
        messages = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=f"""
            Context:
            Vulnerability Description: {current_problem['message']}
            Code Snippet: {current_problem['code']}
            
            Task: You must fix the vulnerability in the provided line of code.
            
            Constraints (Hard Rules - DO NOT VIOLATE):
            ABSOLUTELY NO NEW IMPORTS: It is FORBIDDEN to use, suggest, or mention any function, class, or method that requires a new import statement. This includes modules like ast, json, yaml, etc. Your solution must use only built-in Python functions and types (e.g., str, int, bool, list) or modules that are guaranteed to be already imported in the original code's context (e.g., request from Flask). If you cannot fix it without a new import, you must find an alternative pure Python solution.
            Preserve Syntax and Formatting: You must maximally preserve the original formatting of the line, including:
            Indentation.
            Line breaks.
            Use of single/double quotes.
            Spaces around operators (if they were present).
            The overall structure of the expression (e.g., if it was part of an if condition, it must remain part of a condition).
            Principle of Minimal Change: If the vulnerability can be eliminated by simply removing the dangerous construct without breaking the logic (e.g., replacing eval() with something safe)—this is the priority. Do not unnecessarily complicate the code.
            
            Output Format: Your response must be only the corrected line of Python code, nothing else. No explanations, comments, markdown code blocks ("```python"), or any other text. I expect pure, ready-to-use code as the output.
            """ )
        ]
        result = self.llm.invoke(messages).content
        file_utils.replace_between(state["current_file"], state["current_problem"]["start_line"], state["current_problem"]["end_line"], result)
        #По необходимости прикрутить сохранение каждого примененного решения в какой то файл
        utils.write_str(result, state["track_num"], __name__ + RESPONSE_FORMAT)

        mid_state = state.get("mid_state", "")
        output = "|".join([
            str(state["current_file"]),
            current_problem['message'],
            result
        ])
        mid_state = "\n".join([mid_state, output])
        state["mid_state"] = mid_state
        state["current_problem"] = None
        state["current_file"] = None
        return state

AGENT: Final = SearchSolution()

def node(state: GraphState) -> GraphState:
    return AGENT.run(state)