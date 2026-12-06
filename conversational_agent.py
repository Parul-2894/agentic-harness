import sys

sys.stdout.reconfigure(encoding='utf-8') #soo that emojisd don't crassh in windows.

from openai import OpenAI

client = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")
model="qwen3.5:4b"

def chat(usermessage:str)->str:
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role":"system", "content": "You are a helpful personal assisstant"},
            {"role":"user", "content": usermessage}
        ]
    )
    return response.choices[0].message.content or ""

if __name__ == "__main__":
    while True:
        que = input("Input a question? (q to quit)")
        if que == "q":
            break
        response = chat(que)
        print(response)