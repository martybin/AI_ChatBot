import json
import logging
from pydantic import ValidationError
from langchain_core.messages import ToolMessage


logger = logging.getLogger(__name__)

class ToolRegistry:
    def __init__(self, tools):
        self.tools = {}
        for tool in tools: self.register(tool)

    def register(self, tool):
        if tool.name in self.tools:
            raise ValueError(f"Duplicate tool: {tool.name}")

        self.tools[tool.name] = tool

    def get_tools(self):
        return list(self.tools.values())

    def execute(self, tool_call):
        name = tool_call["name"]
        args = tool_call["args"]
        call_id = tool_call["id"]
        status = "success"

        try:
            if name not in self.tools:
                raise ValueError(f"Unknown tool: {name}")

            selected_tool = self.tools[name]
            result = selected_tool.invoke(args)
            payload = {
            "success": True,
            "data": result
            }

        except (ValidationError, ValueError):
            status = "error"
            payload = {
            "success": False,
            "error": "Invalid tool or arguments."
            }

        except Exception:
            logger.exception("Tool execution failed: %s", name)
            status = "error"
            payload = {
                "success": False,
                "error": "Tool execution failed."
                }

        return ToolMessage(
            content=json.dumps(payload, ensure_ascii=False, default=str),
            tool_call_id=call_id,
            name=name,
            status=status
        )
