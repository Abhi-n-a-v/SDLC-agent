import os
import httpx
import time

tags_response = httpx.get("http://localhost:11434/api/tags", timeout=5)
tags_response.raise_for_status()
available_models = [
    model.get("name")
    for model in tags_response.json().get("models", [])
    if model.get("name")
]
model_name = os.getenv("OLLAMA_MODEL") or next(iter(available_models), None)
if not model_name or model_name not in available_models:
    raise RuntimeError("Select a model already installed in Ollama before running this check.")

t0 = time.time()
res = httpx.post(
    "http://localhost:11434/api/chat",
    json={
        "model": model_name,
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
