"""H5 tool-calling protocol reservation and safe registry."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol, runtime_checkable

from src.models.schemas import ToolCallRequest, ToolCallResult, ToolDefinition

DANGEROUS_TOOL_NAMES = {
    "exec",
    "shell",
    "powershell",
    "cmd",
    "delete_file",
    "remove_file",
    "read_env",
    "read_dotenv",
    "read_sensitive_path",
}


@runtime_checkable
class ToolProtocol(Protocol):
    """Future executable tool boundary."""

    definition: ToolDefinition

    async def call(self, request: ToolCallRequest) -> ToolCallResult:
        """Execute a tool in a future implementation."""


class ToolRegistry:
    """Registry for future safe tools.

    Step 8 only supports registering metadata-bearing tool objects and listing
    their definitions. It does not execute tools or register built-in tools.
    """

    def __init__(self) -> None:
        self._tools: dict[str, ToolProtocol] = {}

    def register(self, tool: ToolProtocol) -> None:
        name = tool.definition.name.strip()
        normalized = name.lower()
        if not name:
            raise ValueError("Tool name cannot be empty.")
        if normalized in DANGEROUS_TOOL_NAMES:
            raise ValueError(f"Dangerous tool names are not allowed: {name}")
        if normalized in self._tools:
            raise ValueError(f"Tool already registered: {name}")
        self._tools[normalized] = tool

    def list_tools(self) -> list[ToolDefinition]:
        return [tool.definition for tool in self._tools.values()]

    def get(self, name: str) -> ToolProtocol | None:
        return self._tools.get(name.strip().lower())

    def names(self) -> Sequence[str]:
        return tuple(tool.definition.name for tool in self._tools.values())


__all__ = [
    "DANGEROUS_TOOL_NAMES",
    "ToolCallRequest",
    "ToolCallResult",
    "ToolDefinition",
    "ToolProtocol",
    "ToolRegistry",
]
