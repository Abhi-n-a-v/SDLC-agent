import httpx
import time

t0 = time.time()
res = httpx.post(
    "http://localhost:11434/api/chat",
    json={
        "model": "qwen3:4b",
        "messages": [
            {"role": "user", "content": "How many letter r are in strawberry? Answer in one word."}
        ],
        "think": False,
        "stream": False,
    },
    timeout=30,
)

print(f"Elapsed: {round(time.time() - t0, 2)} s")
msg = res.json()["message"]
print("Content:", repr(msg.get("content")))
print("Thinking:", repr(msg.get("thinking")))
