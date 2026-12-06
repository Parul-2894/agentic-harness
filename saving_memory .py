import sys

sys.stdout.reconfigure(encoding='utf-8') #soo that emojis don't crash in windows.

import asyncio
import json
from contextlib import AsyncExitStack
from mcp import  ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from openai import OpenAI

from pathlib import Path

client = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")
model="qwen3.5:4b"

workspace = Path(__file__).parent / "workspace"
MEMORY_FILE = Path(__file__).parent / "memory.md"

# MCP_SERVER = {
#     "time": StdioServerParameters(command="uvx", args=["mcp-server-time"]),
#     "fetch": StdioServerParameters(command="uvx", args=["mcp-server-fetch"])
# }

def load_mremory()->str:
    if MEMORY_FILE.is_file():
        return MEMORY_FILE.read_text(encoding="utf-8")
    return "(nothing saved yet)"

def save_memory(fact: str) -> str:
    "Append opne fact aboput the user to long -term memory"
    with MEMORY_FILE.open("a", encoding="utf-8") as f:
        f.write(f"- {fact}\n")
    return f"saved: {fact}"

# tools---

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

tools = {"listfiles": listfiles, "readfiles":readfiles, "writefiles":writefiles, "save_memory": save_memory}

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
            "description": (
                "Saves one short fact about the user to long-term memory"
                "Use whenever you learn something worth remembering: their"
                "name preferences, projects, recurring tasks"
            ),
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
    {
            "type": "function",
            "function": {
                "name": "save_memory",
                "description": "Write content to a file in the workspace.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "fact": {
                            "type": "string"
                        }
                    },
                    "required": ["fact"],
                },
            },
        }
   
]



SYSTEM_PROMPT = """
    You are a helpful personal assistant.
    Here is what you remember about the user from previous sessions;
    {memory}
    When you l;earn a new lasting fact about the user, save it with save memory.
"""
messages = []

def chat(usermessage:str)->str:
    messages.append(
            {"role":"user", "content": usermessage}
        )

    while True:
        response = client.chat.completions.create(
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
            result = tools[call.function.name](**args)
            messages.append({
                "role":"tool",
                "tool_call_id":call.id,
                "content":result
            })
        



if __name__ == "__main__":
    messages = [
        {
            "role": "system", "content": SYSTEM_PROMPT.format(memory=load_mremory())
        }
    ]
    print(f"V4 assistant ( memory loaded ")
    while True:
        que = input("Input a question? (q to quit)")
        if que == "q":
            break
        response = chat(que)
        print(response)



