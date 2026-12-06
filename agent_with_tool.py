import sys
from pathlib import Path
import json
sys.stdout.reconfigure(encoding='utf-8') #soo that emojisd don't crassh in windows.

from openai import OpenAI

client = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")
model="qwen3.5:4b"

workspace = Path(__file__).parent / "workspace"

def listfiles()->str:
    return "\n".join(p.name for p in workspace.iterdir()) or "empty"

def readfiles(filename:str)->str:
    path = workspace / filename
    if not path.is_file():
        return f"File not exists {filename}"
    return path.read_text(encoding="utf-8")

tools = {"listfiles": listfiles, "readfiles":readfiles}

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
]


def chat(usermessage:str)->str:
    messages = [
            {"role":"system", "content": "You are a helpful personal assisstant"},
            {"role":"user", "content": usermessage}
        ]
    response = client.chat.completions.create(
        model=model,
        messages=messages,
        tools=tools_schema
    )
    message = response.choices[0].message
    messages.append(message)

    for call in message.tool_calls:
        args = json.loads(call.function.arguments)
        result = tools[call.function.name](**args)
        messages.append({
            "role":"tool",
            "tool_call_id":call.id,
            "content":result
        })
    final_result = client.chat.completions.create(
        model=model,
        messages=messages
    )
    return final_result.choices[0].message.content



if __name__ == "__main__":
    while True:
        que = input("Input a question? (q to quit)")
        if que == "q":
            break
        response = chat(que)
        print(response)