from collections.abc import Callable
from dataclasses import dataclass

from pydantic import BaseModel

@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    args: type[BaseModel]
    execute: Callable[[BaseModel], str]
    needs_approval: bool = False

    
    def definition(self) -> dict:
        return {
            "type": "function",
            "name": self.name,
            "description": self.description,
            "parameters": self.args.model_json_schema(),
        }
