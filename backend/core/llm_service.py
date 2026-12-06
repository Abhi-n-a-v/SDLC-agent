import json
import logging
import re
import time
from typing import Any, Callable, Dict, Optional, Type, TypeVar
import httpx
from pydantic import BaseModel, ValidationError

from backend.core.config import (
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    LLM_TIMEOUT_SECONDS,
    LLM_MAX_RETRIES,
    LLM_NUM_CTX,
    LLM_NUM_PREDICT,
)

logger = logging.getLogger("sdlc_agent.llm")
T = TypeVar("T", bound=BaseModel)


class LLMServiceError(Exception):
    """Base exception for LLM Service failures."""
    pass


class OllamaConnectionError(LLMServiceError):
    """Raised when Ollama cannot be reached."""
    pass


class LLMTimeoutError(LLMServiceError):
    """Raised when Ollama inference times out."""
    pass


class SchemaValidationError(LLMServiceError):
    """Raised when response fails schema validation after retries."""
    pass


class LLMService:
    def __init__(
        self,
        base_url: str = OLLAMA_BASE_URL,
        model: str = OLLAMA_MODEL,
        timeout_seconds: int = LLM_TIMEOUT_SECONDS,
        max_retries: int = LLM_MAX_RETRIES,
        num_ctx: int = LLM_NUM_CTX,
        num_predict: int = LLM_NUM_PREDICT,
    ):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.num_ctx = num_ctx
        self.num_predict = num_predict

    def check_health(self) -> Dict[str, Any]:
        """Verify Ollama is reachable and model is available."""
        try:
            with httpx.Client(timeout=5.0) as client:
                res = client.get(f"{self.base_url}/api/tags")
                if res.status_code != 200:
                    return {
                        "status": "error",
                        "message": f"Ollama returned HTTP {res.status_code}",
                        "model_present": False,
                    }
                data = res.json()
                models = [m.get("name") for m in data.get("models", [])]
                model_present = any(
                    self.model == m or self.model in m or m.startswith(self.model)
                    for m in models
                )
                return {
                    "status": "ok",
                    "available_models": models,
                    "model_present": model_present,
                    "target_model": self.model,
                }
        except httpx.ConnectError:
            return {
                "status": "unreachable",
                "message": f"Cannot connect to Ollama at {self.base_url}. Ensure 'ollama serve' is running.",
                "model_present": False,
            }
        except Exception as e:
            return {
                "status": "error",
                "message": str(e),
                "model_present": False,
            }

    def _extract_json_block(self, text: str) -> str:
        """Sanitize raw LLM text to extract only the valid JSON string."""
        cleaned = text.strip()

        # Remove thinking tokens if model outputs <think> ... </think>
        cleaned = re.sub(r"<think>.*?</think>", "", cleaned, flags=re.DOTALL).strip()

        # Check for markdown code fences: ```json ... ``` or ``` ... ```
        fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", cleaned)
        if fence_match:
            candidate = fence_match.group(1).strip()
            if candidate.startswith("{") or candidate.startswith("["):
                return candidate

        # Find first '{' or '[' and matching outermost closing '}' or ']'
        start_obj = cleaned.find("{")
        start_arr = cleaned.find("[")

        if start_obj != -1 and (start_arr == -1 or start_obj < start_arr):
            end_obj = cleaned.rfind("}")
            if end_obj != -1 and end_obj > start_obj:
                return cleaned[start_obj : end_obj + 1]
        elif start_arr != -1:
            end_arr = cleaned.rfind("]")
            if end_arr != -1 and end_arr > start_arr:
                return cleaned[start_arr : end_arr + 1]

        return cleaned

    def _repair_truncated_json(self, text: str) -> str:
        """
        Best-effort repair if JSON was cut off near max tokens (unclosed braces/brackets/quotes).
        """
        s = text.strip()
        if not s.startswith("{"):
            return s
        # Remove trailing comma if truncated mid-object/array
        s = re.sub(r",\s*$", "", s)
        # Track open strings and brackets
        in_str = False
        escape = False
        stack = []
        for ch in s:
            if escape:
                escape = False
                continue
            if ch == "\\" and in_str:
                escape = True
                continue
            if ch == '"':
                in_str = not in_str
                continue
            if not in_str:
                if ch in "{[":
                    stack.append("}" if ch == "{" else "]")
                elif ch in "}]" and stack:
                    stack.pop()
        if in_str:
            s += '"'
        s = re.sub(r",\s*$", "", s)
        while stack:
            s += stack.pop()
        return s

    def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        schema_class: Type[T],
        temperature: float = 0.1,
        max_tokens: Optional[int] = None,
        progress_callback: Optional[Callable[[int], None]] = None,
    ) -> T:
        """
        Executes a streaming chat prompt and validates that the result parses into schema_class.
        Uses bounded num_predict, GPU-friendly num_ctx, keep_alive, and retry on malformed JSON.
        """
        schema_dict = schema_class.model_json_schema()
        expected_keys = list(schema_dict.get("properties", {}).keys())

        instruction = (
            f"\n\nCRITICAL: Return ONLY a single valid raw JSON object with top-level keys:\n"
            f"{expected_keys}\n"
            f"Keep descriptions concise. No preamble, no markdown commentary, no thinking text."
        )

        full_system = f"{system_prompt}\n{instruction}"
        messages = [
            {"role": "system", "content": full_system},
            {"role": "user", "content": user_prompt},
        ]

        predict_limit = max_tokens or self.num_predict
        is_qwen3 = "qwen3" in self.model.lower()

        last_error = None
        for attempt in range(1, self.max_retries + 2):
            t_start = time.time()
            logger.info(
                f"LLM request to {self.model} for {schema_class.__name__} "
                f"(attempt {attempt}/{self.max_retries + 1}, max_tokens={predict_limit})"
            )

            try:
                timeout = httpx.Timeout(
                    connect=10.0,
                    read=float(self.timeout_seconds),
                    write=10.0,
                    pool=10.0,
                )
                payload: Dict[str, Any] = {
                    "model": self.model,
                    "messages": messages,
                    "options": {
                        "temperature": temperature,
                        "num_ctx": self.num_ctx,
                        "num_predict": predict_limit,
                        "repeat_penalty": 1.1,
                        "top_p": 0.9,
                    },
                    "keep_alive": "15m",
                    "stream": True,
                }
                if is_qwen3:
                    payload["think"] = False
                else:
                    payload["format"] = "json"

                content_parts = []
                thinking_parts = []
                token_count = 0

                with httpx.Client(timeout=timeout) as client:
                    with client.stream("POST", f"{self.base_url}/api/chat", json=payload) as res:
                        if res.status_code == 404:
                            raise OllamaConnectionError(
                                f"Model '{self.model}' not found in Ollama. Pull it with: ollama pull {self.model}"
                            )
                        if res.status_code != 200:
                            body = res.read().decode("utf-8", errors="replace")
                            # If Ollama rejects "think": false on older versions, retry without it
                            if res.status_code == 400 and is_qwen3 and "think" in payload:
                                payload.pop("think", None)
                                is_qwen3 = False
                                continue
                            raise LLMServiceError(
                                f"Ollama returned HTTP error {res.status_code}: {body}"
                            )

                        for line in res.iter_lines():
                            if not line:
                                continue
                            chunk = json.loads(line)
                            msg_chunk = chunk.get("message", {})
                            if msg_chunk.get("content"):
                                content_parts.append(msg_chunk["content"])
                                token_count += 1
                            elif msg_chunk.get("thinking"):
                                thinking_parts.append(msg_chunk["thinking"])
                                token_count += 1

                            if progress_callback and token_count % 25 == 0:
                                progress_callback(token_count)

                            if chunk.get("done"):
                                break

                raw_content = "".join(content_parts).strip()
                if not raw_content and thinking_parts:
                    raw_content = "".join(thinking_parts).strip()

                elapsed = round(time.time() - t_start, 2)
                logger.info(
                    f"LLM generated {token_count} chunks in {elapsed}s for {schema_class.__name__}"
                )

            except httpx.ConnectError as e:
                raise OllamaConnectionError(
                    f"Failed to connect to local Ollama at {self.base_url}. Make sure Ollama is running."
                ) from e
            except httpx.ReadTimeout as e:
                raise LLMTimeoutError(
                    f"Ollama request timed out after {self.timeout_seconds} seconds."
                ) from e
            except LLMServiceError:
                raise
            except Exception as e:
                raise LLMServiceError(f"Unexpected error communicating with Ollama: {str(e)}") from e

            # Extract and parse JSON (with truncation repair fallback)
            cleaned_json = self._extract_json_block(raw_content)

            try:
                try:
                    parsed_dict = json.loads(cleaned_json, strict=False)
                except json.JSONDecodeError:
                    repaired = self._repair_truncated_json(cleaned_json)
                    parsed_dict = json.loads(repaired, strict=False)

                validated_model = schema_class.model_validate(parsed_dict)
                logger.info(f"Schema {schema_class.__name__} validated on attempt {attempt}")
                return validated_model

            except json.JSONDecodeError as err:
                last_error = f"Malformed JSON: {str(err)}. Preview: {cleaned_json[:200]}"
                logger.warning(f"Attempt {attempt} failed JSON decode: {last_error}")
            except ValidationError as err:
                last_error = f"Pydantic Validation failed: {err.errors()[:5]}"
                logger.warning(f"Attempt {attempt} failed schema validation: {last_error}")
            except Exception as err:
                last_error = f"Unexpected parse error: {str(err)}"
                logger.warning(f"Attempt {attempt} failed: {last_error}")

            # Append concise corrective feedback for retry
            if attempt <= self.max_retries:
                messages.append({"role": "assistant", "content": raw_content[:1200]})
                messages.append(
                    {
                        "role": "user",
                        "content": (
                            f"Fix this validation error and return compact valid JSON with keys {expected_keys}:\n{last_error[:400]}"
                        ),
                    }
                )

        raise SchemaValidationError(
            f"Failed to produce valid {schema_class.__name__} after {self.max_retries + 1} attempts. Last error: {last_error}"
        )
