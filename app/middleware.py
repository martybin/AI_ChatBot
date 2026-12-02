import logging
from langchain.agents.middleware import wrap_tool_call
from langchain_core.messages import ToolMessage
from pydantic import ValidationError
from app.config import Config

logger = logging.getLogger(__name__)

@wrap_tool_call
async def tool_error_handler(request, handler):
    tool_name = request.tool_call['name']
    if Config.DEBUG:
        logger.info('Executing tool: %s', tool_name)

    try:
        result = await handler(request)
        return result

    except ValidationError:
        error_message = "Invalid tool arguments."

    except ValueError:
        error_message = "Invalid value for this operation."

    except Exception:
        logger.exception(
            "Tool failed: %s",
            tool_name
        )
        error_message = "Tool execution failed."

    return ToolMessage(
        content=error_message,
        tool_call_id=request.tool_call["id"],
        name=tool_name,
        status="error"
    )
