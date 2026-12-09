
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI, AuthenticationError, APIConnectionError, APIStatusError


# --------------------------------------------------
# 1. Load environment variables from project root
# --------------------------------------------------

ROOT_DIR = Path(__file__).resolve().parents[2]
ENV_FILE = ROOT_DIR / ".env"

load_dotenv(ENV_FILE, override=True)


# --------------------------------------------------
# 2. Read configuration
# --------------------------------------------------

API_KEY = os.getenv("OLLAMA_API_KEY", "").strip()

BASE_URL = os.getenv(
    "OLLAMA_CLOUD_BASE_URL",
    "https://ollama.com/v1"
).strip()

MODEL = os.getenv(
    "OLLAMA_MODEL",
    "deepseek-v4.1-flash"
).strip()

TIMEOUT = int(os.getenv("LLM_TIMEOUT_SECONDS", "120"))
MAX_RETRIES = int(os.getenv("LLM_MAX_RETRIES", "2"))


# --------------------------------------------------
# 3. Validate configuration
# --------------------------------------------------

if not ENV_FILE.exists():
    raise FileNotFoundError(
        f".env file not found at: {ENV_FILE}"
    )

if not API_KEY:
    raise ValueError(
        "OLLAMA_API_KEY is missing. Add your Ollama Cloud API key to .env"
    )

if not BASE_URL:
    raise ValueError("OLLAMA_CLOUD_BASE_URL is empty.")

if not MODEL:
    raise ValueError("OLLAMA_MODEL is empty.")


# --------------------------------------------------
# 4. Initialize Ollama Cloud client
# --------------------------------------------------

client = OpenAI(
    base_url=BASE_URL,
    api_key=API_KEY,
    timeout=TIMEOUT,
    max_retries=MAX_RETRIES
)


# --------------------------------------------------
# 5. Generate response
# --------------------------------------------------

def generate_response(prompt: str) -> str:

    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    try:
        completion = client.chat.completions.create(
            model=MODEL,
            messages=[
                {
                    "role": "user",
                    "content": prompt.strip()
                }
            ],
            temperature=0.3
        )

        return completion.choices[0].message.content or ""

    except AuthenticationError:
        raise RuntimeError(
            "Ollama Cloud authentication failed (401). "
            "Check your API key and account access."
        )

    except APIConnectionError:
        raise RuntimeError(
            "Could not connect to Ollama Cloud. "
            "Check your internet connection."
        )

    except APIStatusError as error:
        raise RuntimeError(
            f"Ollama API error: HTTP {error.status_code}. "
            f"Details: {error.message}"
        )


# --------------------------------------------------
# 6. Test connection
# --------------------------------------------------

if __name__ == "__main__":

    print("=" * 50)
    print("OLLAMA CLOUD CONNECTION TEST")
    print("=" * 50)

    print("Environment file:", ENV_FILE)
    print("API key loaded:", bool(API_KEY))
    print("Base URL:", BASE_URL)
    print("Model:", MODEL)

    try:
        response = generate_response(
            "Explain RAG (Retrieval-Augmented Generation) "
            "in simple words in three sentences."
        )

        print("\nSUCCESS: Ollama Cloud connected!")
        print("-" * 50)
        print(response)

    except Exception as error:
        print("\nCONNECTION FAILED")
        print(error)
