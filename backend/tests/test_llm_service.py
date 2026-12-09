import pytest
from unittest.mock import Mock

from backend.core.llm_service import LLMService, OllamaModelUnavailableError
from backend.schemas.requirement_schema import RequirementDocument


def test_model_discovery_uses_local_ollama_tags_endpoint(monkeypatch):
    requested_urls = []
    model_data = [
        {
            "name": "granite:2b",
            "size": 1234,
            "details": {"family": "granite", "parameter_size": "2.0B"},
        }
    ]

    class FakeResponse:
        status_code = 200

        @staticmethod
        def json():
            return {"models": model_data}

    class FakeClient:
        def __init__(self, timeout):
            self.timeout = timeout

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

        @staticmethod
        def get(url):
            requested_urls.append(url)
            return FakeResponse()

    monkeypatch.setattr("backend.core.llm_service.httpx.Client", FakeClient)
    service = LLMService(base_url="http://localhost:11434/")

    assert service.list_available_models() == model_data
    assert requested_urls == ["http://localhost:11434/api/tags"]


def test_generation_is_blocked_when_selected_model_is_not_installed(monkeypatch):
    service = LLMService(model="missing:latest")
    client = Mock()
    monkeypatch.setattr("backend.core.llm_service.httpx.Client", client)
    monkeypatch.setattr(
        service,
        "list_available_models",
        lambda: [{"name": "installed:latest"}],
    )

    with pytest.raises(OllamaModelUnavailableError, match="unavailable"):
        service.generate_structured(
            system_prompt="Generate a document.",
            user_prompt="Create a software project specification.",
            schema_class=RequirementDocument,
        )
    client.assert_not_called()
