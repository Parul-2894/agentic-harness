import sys

sys.stdout.reconfigure(encoding='utf-8') #soo that emojis don't crash in windows.

import asyncio
import json
from contextlib import AsyncExitStack
from mcp import  ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from openai import AsyncOpenAI

from pathlib import Path

client = AsyncOpenAI(base_url="http://localhost:11434/v1", api_key="ollama")
model="qwen3.5:4b"

workspace = Path(__file__).parent / "workspace"


MCP_SERVER = {
    "time": StdioServerParameters(command="uvx", args=["mcp-server-time"]),
    "fetch": StdioServerParameters(command="uvx", args=["mcp-server-fetch"])
}

def listfiles()->str:
    return "\n".join(p.name for p in workspace.iterdir()) or "empty"

def readfiles(filename:str)->str:
    path = workspace / filename
    if not path.is_file():
        return f"File not exists {filename}"
    return path.read_text(encoding="utf-8")

def writefiles(filename:str, content:str)->str:
    (workspace/filename).write_text(content)
    return f"wrote{filename}"

tools = {"listfiles": listfiles, "readfiles":readfiles, "writefiles":writefiles}

tools_schema = [
    {
        "type": "function",
        "function": {
            "name": "listfiles",
            "description": "List the files in the workspace.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "readfiles",
            "description": "Read the contents of a file in the workspace.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filename": {
                        "type": "string",
                        "description": "Name of the workspace file to read.",
                    },
                },
                "required": ["filename"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "writefiles",
            "description": "Write content to a file in the workspace.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filename": {
                        "type": "string",
                        "description": "Name of the workspace file to write.",
                    },
                    "content": {
                        "type": "string",
                        "description": "Text content to write to the file.",
                    },
                },
                "required": ["filename", "content"],
            },
        },
    },
]


mcp_sessions:dict[str, ClientSession] = {}

async def connect_mcp(stack:AsyncExitStack):
    #Launch each MCP server and merge its tool into the Tool Schema 
    for name, params  in MCP_SERVER.items():
        read, write = await stack.enter_async_context(stdio_client(params))
        session = await stack.enter_async_context(ClientSession(read, write))
        await session.initialize()

        tools = (await session.list_tools()).tools
        for tool in tools:
            mcp_sessions[tool.name] = session
            tools_schema.append({
                "type": "function",
                "function":{
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.input_schema
                }
            })

        print(f"mcp{name} server connected {name}: {[t.name for t in tools]}")

async def call_tool(name:str, args: dict)->str:
    if name in tools:
        return tools[name](**args)
    else:
        result = await mcp_sessions[name].call_tool(name, args)
        return "\n".join(c.text for c in result.content if hasattr(c,"text"))







async def chat(usermessage:str)->str:
    messages = [
            {"role":"system", "content": "You are a helpful personal assisstant"},
            {"role":"user", "content": usermessage}
        ]

    while True:
        response = await client.chat.completions.create(
            model=model,
            messages=messages,
            tools=tools_schema
        )
        message = response.choices[0].message
        messages.append(message)

        if not message.tool_calls:
            return message.content or ""
        
        for call in message.tool_calls:
            args = json.loads(call.function.arguments)
            result = await call_tool(call.function.name, args)
            messages.append({
                "role":"tool",
                "tool_call_id":call.id,
                "content":result
            })
        

async def main():
    async with AsyncExitStack() as stack:
        await connect_mcp(stack)
        print("connected")
        try:
            while True:
                que = await asyncio.to_thread(input, "\n You:")
                if que == "q":
                    break
                response = await chat(que)
                print("f\n Assistant", response)
        except Exception as e:
            print("Error", e)


if __name__ == "__main__":
    asyncio.run(main())



