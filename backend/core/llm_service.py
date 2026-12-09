import json
import logging
import re
import copy
import threading
import time
from typing import Any, Callable, Dict, Optional, Type, TypeVar
import httpx
from pydantic import BaseModel, ValidationError

from backend.core.config import (
    OLLAMA_BASE_URL,
    OLLAMA_API_KEY,
    OLLAMA_CLOUD_BASE_URL,
    OLLAMA_MODEL,
    LLM_TIMEOUT_SECONDS,
    LLM_MAX_RETRIES,
    LLM_NUM_CTX,
    LLM_NUM_PREDICT,
)
from backend.core.model_catalog import build_model_entry, parse_official_cloud_catalog

logger = logging.getLogger("sdlc_agent.llm")
T = TypeVar("T", bound=BaseModel)


class LLMServiceError(Exception):
    """Base exception for LLM Service failures."""
    pass


class OllamaConnectionError(LLMServiceError):
    """Raised when Ollama cannot be reached."""
    pass


class OllamaModelUnavailableError(LLMServiceError):
    """Raised when the selected model is not available from its provider."""
    pass


class OllamaCloudAuthenticationError(LLMServiceError):
    """Raised when Ollama Cloud credentials are missing or rejected."""
    pass


class OllamaCloudConnectionError(LLMServiceError):
    """Raised when Ollama Cloud cannot be reached."""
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
        provider: str = "local",
        api_key: str = OLLAMA_API_KEY,
        cloud_base_url: str = OLLAMA_CLOUD_BASE_URL,
    ):
        self.base_url = base_url.rstrip("/")
        self.cloud_base_url = cloud_base_url.rstrip("/")
        self.api_key = api_key.strip()
        self.provider = provider
        self.model = model
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.num_ctx = num_ctx
        self.num_predict = num_predict
        self._selection_lock = threading.RLock()
        self._catalog_lock = threading.RLock()
        self._catalog_cache: Optional[Dict[str, Any]] = None
        self._catalog_cache_time = 0.0

    @property
    def cloud_api_key_configured(self) -> bool:
        return bool(self.api_key)

    def select_model(self, provider: str, model: str) -> None:
        if provider not in {"local", "cloud"}:
            raise ValueError(f"Unknown Ollama provider: {provider}")
        with self._selection_lock:
            self.provider = provider
            self.model = model

    def _selection_snapshot(self) -> tuple[str, str]:
        with self._selection_lock:
            return self.provider, self.model

    def list_available_models(self) -> list[Dict[str, Any]]:
        """Return models currently installed in the local Ollama instance."""
        return self._list_models_from(self.base_url, "local")

    def list_cloud_models(self) -> list[Dict[str, Any]]:
        """Return models currently exposed by Ollama's official cloud catalog API."""
        return self._list_models_from(self.cloud_base_url, "cloud")

    def _list_models_from(self, base_url: str, provider: str) -> list[Dict[str, Any]]:
        try:
            with httpx.Client(timeout=5.0) as client:
                catalog_url = (
                    f"{base_url}/api/tags"
                    if provider == "local"
                    else f"{base_url}/tags"
                )
                res = client.get(catalog_url)
                if res.status_code != 200:
                    error_type = (
                        OllamaCloudAuthenticationError
                        if provider == "cloud" and res.status_code in {401, 403}
                        else OllamaCloudConnectionError if provider == "cloud"
                        else OllamaConnectionError
                    )
                    raise error_type(
                        f"Ollama {provider} catalog returned HTTP {res.status_code}."
                    )
                data = res.json()
                if not isinstance(data, dict) or not isinstance(data.get("models"), list):
                    error_type = OllamaCloudConnectionError if provider == "cloud" else OllamaConnectionError
                    raise error_type(f"Ollama {provider} returned an invalid model list.")

                models = []
                for item in data["models"]:
                    if not isinstance(item, dict):
                        continue
                    name = item.get("name") or item.get("model")
                    if isinstance(name, str) and name:
                        models.append({**item, "name": name})
                return models
        except httpx.ConnectError as e:
            if provider == "cloud":
                raise OllamaCloudConnectionError(
                    "Cannot connect to Ollama Cloud. Check your internet connection and try again."
                ) from e
            raise OllamaConnectionError(
                f"Cannot connect to Ollama at {self.base_url}. Start the Ollama Desktop application and keep it running."
            ) from e
        except httpx.HTTPError as e:
            error_type = OllamaCloudConnectionError if provider == "cloud" else OllamaConnectionError
            raise error_type(f"Could not retrieve models from Ollama {provider}: {e}") from e
        except ValueError as e:
            error_type = OllamaCloudConnectionError if provider == "cloud" else OllamaConnectionError
            raise error_type(f"Ollama {provider} returned invalid model-list JSON: {e}") from e

    def _local_model_metadata(self, model: Dict[str, Any]) -> Dict[str, Any]:
        """Read local model details without loading or installing model weights."""
        if model.get("capabilities") and model.get("model_info"):
            return model
        try:
            with httpx.Client(timeout=5.0) as client:
                response = client.post(
                    f"{self.base_url}/api/show",
                    json={"model": model["name"]},
                )
                if response.status_code != 200:
                    return model
                details = response.json()
                if not isinstance(details, dict):
                    return model
                return {**model, **details}
        except httpx.HTTPError as error:
            logger.warning("Could not retrieve metadata for local model %s: %s", model["name"], error)
            return model
        except ValueError as error:
            logger.warning("Ollama returned invalid metadata for local model %s: %s", model["name"], error)
            return model

    def list_model_catalog(self, force_refresh: bool = False) -> Dict[str, Any]:
        """Combine verified local and official cloud model listings and published metadata."""
        with self._catalog_lock:
            if (
                not force_refresh
                and self._catalog_cache is not None
                and time.monotonic() - self._catalog_cache_time < 60
            ):
                return copy.deepcopy(self._catalog_cache)

        source_status: Dict[str, Dict[str, Any]] = {}
        raw_models: Dict[str, list[Dict[str, Any]]] = {"local": [], "cloud": []}

        try:
            raw_models["local"] = self.list_available_models()
            raw_models["local"] = [
                self._local_model_metadata(model) for model in raw_models["local"]
            ]
            source_status["local"] = {"status": "available", "message": None}
        except OllamaConnectionError as error:
            source_status["local"] = {"status": "unavailable", "message": str(error)}

        try:
            raw_models["cloud"] = self.list_cloud_models()
            source_status["cloud"] = {"status": "available", "message": None}
        except OllamaCloudAuthenticationError as error:
            source_status["cloud"] = {"status": "authentication_error", "message": str(error)}
        except OllamaCloudConnectionError as error:
            source_status["cloud"] = {"status": "unavailable", "message": str(error)}

        official_metadata: Dict[str, Dict[str, Any]] = {}
        if raw_models["cloud"]:
            try:
                with httpx.Client(timeout=8.0) as client:
                    response = client.get("https://ollama.com/search?c=cloud")
                    if response.status_code != 200:
                        source_status["cloud_metadata"] = {
                            "status": "unavailable",
                            "message": f"Ollama's public catalog page returned HTTP {response.status_code}.",
                        }
                    else:
                        official_metadata = parse_official_cloud_catalog(response.text)
                        source_status["cloud_metadata"] = {
                            "status": "available",
                            "message": None,
                        }
            except httpx.HTTPError as error:
                source_status["cloud_metadata"] = {
                    "status": "unavailable",
                    "message": f"Could not retrieve optional cloud descriptions: {error}",
                }

        catalog = []
        for provider in ("local", "cloud"):
            for model in raw_models[provider]:
                metadata = None
                if provider == "cloud":
                    model_base = model["name"].split(":", 1)[0].lower()
                    metadata = official_metadata.get(model_base)
                catalog.append(build_model_entry(provider, model, metadata))
        catalog.sort(key=lambda model: (model["provider"], model["name"].lower()))

        result = {
            "models": catalog,
            "sources": source_status,
            "available_models": {
                provider: [model["name"] for model in raw_models[provider]]
                for provider in ("local", "cloud")
            },
            "cloud_api_key_configured": self.cloud_api_key_configured,
        }
        with self._catalog_lock:
            self._catalog_cache = copy.deepcopy(result)
            self._catalog_cache_time = time.monotonic()
        return result

    def check_health(self) -> Dict[str, Any]:
        """Return selected-provider status without exposing cloud credentials."""
        provider, selected_model = self._selection_snapshot()
        if provider == "cloud" and not self.cloud_api_key_configured:
            return {
                "status": "model_unavailable",
                "connection_status": "cloud_credentials_missing",
                "message": (
                    "Ollama Cloud model selected, but OLLAMA_API_KEY is not configured in backend/.env. "
                    "Prompts will be sent to Ollama Cloud after a key is configured."
                ),
                "base_url": self.cloud_base_url,
                "models": [],
                "available_models": [],
                "target_model": selected_model or None,
                "target_provider": provider,
                "model_present": False,
                "model_available": False,
            }
        try:
            models = self.list_cloud_models() if provider == "cloud" else self.list_available_models()
        except (OllamaConnectionError, OllamaCloudConnectionError) as e:
            return {
                "status": "unreachable",
                "connection_status": "disconnected",
                "message": str(e),
                "base_url": self.cloud_base_url if provider == "cloud" else self.base_url,
                "models": [],
                "available_models": [],
                "target_model": selected_model or None,
                "target_provider": provider,
                "model_present": False,
                "model_available": False,
            }
        except OllamaCloudAuthenticationError as e:
            return {
                "status": "error",
                "connection_status": "disconnected",
                "message": str(e),
                "base_url": self.cloud_base_url,
                "models": [],
                "available_models": [],
                "target_model": selected_model or None,
                "target_provider": provider,
                "model_present": False,
                "model_available": False,
            }
        except LLMServiceError as e:
            return {
                "status": "error",
                "connection_status": "disconnected",
                "message": str(e),
                "base_url": self.cloud_base_url if provider == "cloud" else self.base_url,
                "models": [],
                "available_models": [],
                "target_model": selected_model or None,
                "target_provider": provider,
                "model_present": False,
                "model_available": False,
            }

        model_names = [model["name"] for model in models]
        model_present = bool(selected_model and selected_model in model_names)
        message = None
        if not model_present:
            if not models and not self.model:
                message = "Ollama is connected, but no models are available from this provider."
            elif not selected_model:
                message = "No model is selected. Select a model in Settings."
            else:
                message = (
                    f"Selected {provider} model '{selected_model}' is unavailable. "
                    "Refresh the model catalog and select an available model."
                )
        return {
            "status": "ok" if model_present else "model_unavailable",
            "connection_status": "connected" if model_present else "model_unavailable",
            "message": message,
            "base_url": self.cloud_base_url if provider == "cloud" else self.base_url,
            "models": models,
            "available_models": model_names,
            "target_model": selected_model or None,
            "target_provider": provider,
            "model_present": model_present,
            "model_available": model_present,
        }

    def test_connection(self) -> Dict[str, Any]:
        """Check local availability or validate cloud credentials without making inference calls."""
        provider, selected_model = self._selection_snapshot()
        base_url = self.cloud_base_url if provider == "cloud" else self.base_url
        if provider == "local":
            return self.check_health()
        if not self.api_key:
            return {
                "status": "unreachable",
                "connection_status": "cloud_credentials_missing",
                "message": "Set OLLAMA_API_KEY in backend/.env to test Ollama Cloud authentication.",
                "base_url": base_url,
                "target_model": selected_model or None,
                "target_provider": provider,
                "model_present": False,
                "model_available": False,
            }
        try:
            with httpx.Client(timeout=8.0) as client:
                response = client.get(
                    f"{self.cloud_base_url}/balance",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                )
            if response.status_code in {401, 403}:
                raise OllamaCloudAuthenticationError(
                    "Ollama Cloud rejected the configured API key. Check or replace OLLAMA_API_KEY."
                )
            if response.status_code != 200:
                raise OllamaCloudConnectionError(
                    f"Ollama Cloud connection test returned HTTP {response.status_code}."
                )
            return {
                "status": "ok",
                "connection_status": "connected",
                "message": "Ollama Cloud authentication succeeded. Inference prompts are sent to Ollama Cloud.",
                "base_url": base_url,
                "target_model": selected_model or None,
                "target_provider": provider,
                "model_present": bool(selected_model),
                "model_available": bool(selected_model),
            }
        except OllamaCloudAuthenticationError as error:
            return {
                "status": "error",
                "connection_status": "disconnected",
                "message": str(error),
                "base_url": base_url,
                "target_model": selected_model or None,
                "target_provider": provider,
                "model_present": False,
                "model_available": False,
            }
        except httpx.ConnectError as error:
            return {
                "status": "unreachable",
                "connection_status": "disconnected",
                "message": "Cannot connect to Ollama Cloud. Check your internet connection and try again.",
                "base_url": base_url,
                "target_model": selected_model or None,
                "target_provider": provider,
                "model_present": False,
                "model_available": False,
            }
        except httpx.HTTPError as error:
            return {
                "status": "error",
                "connection_status": "disconnected",
                "message": f"Ollama Cloud connection test failed: {error}",
                "base_url": base_url,
                "target_model": selected_model or None,
                "target_provider": provider,
                "model_present": False,
                "model_available": False,
            }

    def require_available_model(
        self,
        provider: Optional[str] = None,
        model: Optional[str] = None,
    ) -> None:
        """Fail before inference if credentials or the selected provider model are unavailable."""
        if provider is None or model is None:
            current_provider, current_model = self._selection_snapshot()
            provider = provider or current_provider
            model = model or current_model
        if not model:
            raise OllamaModelUnavailableError(
                "No Ollama model is selected. Open Settings and select an available model."
            )
        if provider == "cloud" and not self.api_key:
            raise OllamaCloudAuthenticationError(
                "Ollama Cloud is selected, but OLLAMA_API_KEY is missing from backend/.env."
            )
        models = self.list_cloud_models() if provider == "cloud" else self.list_available_models()
        model_names = [item["name"] for item in models]
        if model not in model_names:
            raise OllamaModelUnavailableError(
                f"Selected {provider} model '{model}' is unavailable. Refresh the catalog and select an available model."
            )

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
        self.require_available_model()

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
                            raise OllamaModelUnavailableError(
                                f"Selected model '{self.model}' is no longer available. Refresh the model list in Settings and select an installed model."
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
