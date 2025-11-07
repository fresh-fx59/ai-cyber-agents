from dataclasses import dataclass


@dataclass
class ActionItem:
    command: str
    order: int
    requires_sudo: bool = False
    command_result: str = None