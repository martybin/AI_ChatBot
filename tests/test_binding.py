from langchain_ollama import ChatOllama
from langchain_core.tools import tool
from langchain_core.messages import HumanMessage, ToolMessage


llm = ChatOllama(
    model='mimo-v2.6:9b',
    temperature=0.3
)

@tool
def multiply(a: int, b: int) -> int:
    """
    Multiply two integer numbers.
    """
    return a * b

llm_with_tools = llm.bind_tools([multiply])

messages = [
    HumanMessage(
        content="حاصل ضرب 5 در 29 چقدر است؟"
    )
]

response = llm_with_tools.invoke(messages)
messages.append(response)

for tool_call in response.tool_calls:
    if tool_call["name"] == "multiply":
        result = multiply.invoke(tool_call["args"])
        print("Tool Result:", result)

        tool_message = ToolMessage(
            content=str(result),
            tool_call_id=tool_call["id"],
            name=tool_call["name"]
        )
        messages.append(tool_message)

final_response = llm_with_tools.invoke(messages)
print("AI:", final_response.content)
