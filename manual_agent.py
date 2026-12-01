from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, ToolMessage, SystemMessage
from langchain_core.tools import tool
from app.tools.calculator import add, multiply


tools = [add, multiply]
tool_registry = {t.name: t for t in tools}

llm = ChatOllama(
    model="qwen3.5:9b",
    temperature=0
).bind_tools(tools)


messages = [
    SystemMessage(
        content="""
        You are a helpful Persian assistant.
        Use tools for mathematical calculations.
        Always answer in Persian.
        """
    ),

    HumanMessage(
        content="ابتدا 25 را در 12 ضرب کن و سپس 50 واحد به نتیجه اضافه کن."
    )
]

for step in range(10):
    response = llm.invoke(messages)
    messages.append(response)
    if not response.tool_calls:
        print("AI:", response.content)
        break

    for tool_call in response.tool_calls:
        tool_name = tool_call["name"]
        tool_args = tool_call["args"]

        print("Executing:", tool_name)
        print("Arguments:", tool_args)

        selected_tool = tool_registry[tool_name]
        result = selected_tool.invoke(tool_args)
        messages.append(
            ToolMessage(
                content=str(result),
                tool_call_id=tool_call["id"],
                name=tool_name
            )
        )

else:
    print("Agent reached maximum iterations.")
