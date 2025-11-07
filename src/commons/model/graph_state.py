import operator
from typing import Annotated, List, Dict, Any, Optional

from typing_extensions import TypedDict

from src.track2_network_security.model.action_item import ActionItem


class GraphState(TypedDict, total=False):
    """
    Унифицированное состояние графа.
    Используется как общее хранилище данных между агентами.
    """

    # Общие поля
    initial_state: Optional[str]  # исходные данные/вход
    agent_outputs: Annotated[List[str], operator.add]  # промежуточные ответы агентов
    validation_result: bool  # результат валидации
    validation_msg: Optional[str] # текст валидации при наличии ошибок
    retry_count: int  # количество повторов
    track_num: int # номер решаемой задачи

    # поля для track2
    action_plan: Optional[str]
    executed_actions: [ActionItem]

    # Финальные поля
    summary: Optional[str]  # итоговый вывод/ответ

    # Поля для RAG
    retrieved_context: Optional[List[str]]  # полученные из БД/вектора документы
    metadata: Optional[Dict[str, Any]]  # дополнительная информация о запросе/документах

    # Поля для ошибок
    exception_msg: Optional[str]  # текст ошибки

    # Extra fields, remove when possible
    mid_state: str
    target_file_path: str # This field, like several others, may be redundant, but it is currently required for the design. Consider refactoring in the future.
    understanding_result: str
    retrieval_result: str
    reasoning_result: str
    problematic_files: set[str] # Проблемные файлы для обработки
    current_file: Optional[str]  # Текущий обрабатываемый файл
    current_problem: Optional[str]  # Текущая проблема

def default_graph_state() -> GraphState:
    """
    Возвращает дефолтное состояние графа.
    Returns the default state of the graph.
    This is convenient for initializing the graph without extra manual setup.
    """
    return GraphState(
        initial_state=None,
        agent_outputs=[],
        retry_count=0,
        validation_result=False,
        summary=None,
        retrieved_context=None,
        metadata=None,
        exception_msg=None,
        current_file=None,
        current_problem=None
    )
