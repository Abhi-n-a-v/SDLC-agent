from fastapi.testclient import TestClient
import pytest

from backend.api import routes
from backend.core.llm_service import OllamaConnectionError, OllamaModelUnavailableError
from backend.core.prompt_validation import (
    EMPTY_PROMPT_MESSAGE,
    GREETING_PROMPT_MESSAGE,
    UNRELATED_PROMPT_MESSAGE,
    VAGUE_PROMPT_MESSAGE,
)
from backend.database.database import init_db
from backend.database.models import AppSettingsRepository, ProjectRepository
from backend.main import app

client = TestClient(app)

INVALID_IDEAS = [
    ("", EMPTY_PROMPT_MESSAGE),
    (" \t ", EMPTY_PROMPT_MESSAGE),
    ("Hi", GREETING_PROMPT_MESSAGE),
    ("asdf qwer zxcv", UNRELATED_PROMPT_MESSAGE),
    ("Build an app", VAGUE_PROMPT_MESSAGE),
]


def test_api_health():
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert "status" in data
    assert "llm" in data


def test_api_projects_crud():
    # 1. Create project
    create_payload = {
        "name": "E2E Test Project",
        "idea": "An offline inventory management system with barcodes",
        "budget": "$15,000",
        "timeline": "3 months",
    }
    res = client.post("/api/projects", json=create_payload)
    assert res.status_code == 201
    proj = res.json()
    proj_id = proj["id"]
    assert proj["name"] == "E2E Test Project"

    # 2. List projects
    res = client.get("/api/projects")
    assert res.status_code == 200
    projects = res.json()
    assert any(p["id"] == proj_id for p in projects)

    # 3. Get single project
    res = client.get(f"/api/projects/{proj_id}")
    assert res.status_code == 200
    assert res.json()["id"] == proj_id

    # 4. Delete project
    res = client.delete(f"/api/projects/{proj_id}")
    assert res.status_code == 200

    # 5. Verify deleted
    res = client.get(f"/api/projects/{proj_id}")
    assert res.status_code == 404


@pytest.mark.parametrize(("idea", "expected_message"), INVALID_IDEAS)
def test_create_project_rejects_invalid_ideas(idea, expected_message):
    res = client.post(
        "/api/projects",
        json={"name": "Invalid Project", "idea": idea},
    )

    assert res.status_code == 422
    assert res.json()["detail"] == expected_message


@pytest.mark.parametrize(("idea", "expected_message"), INVALID_IDEAS)
@pytest.mark.parametrize("operation", ["analyze", "execute", "single_agent"])
def test_invalid_existing_project_cannot_reach_an_agent(
    idea, expected_message, operation, monkeypatch
):
    project = ProjectRepository.create(name="Invalid Existing Project", idea=idea)
    agent_calls = []

    def unexpected_agent_call(*args, **kwargs):
        agent_calls.append((args, kwargs))
        raise AssertionError("Invalid project prompt reached an agent")

    monkeypatch.setattr(routes.orchestrator, "analyze_prompt", unexpected_agent_call)
    monkeypatch.setattr(routes.orchestrator, "run_full_workflow", unexpected_agent_call)
    monkeypatch.setattr(routes.orchestrator, "run_single_agent", unexpected_agent_call)

    try:
        if operation == "analyze":
            response = client.post(f"/api/projects/{project['id']}/analyze")
        elif operation == "execute":
            response = client.post(f"/api/projects/{project['id']}/execute", json={})
        else:
            response = client.post(
                f"/api/projects/{project['id']}/agent/Requirement%20Agent"
            )

        assert response.status_code == 422
        assert response.json()["detail"] == expected_message
        assert agent_calls == []
    finally:
        ProjectRepository.delete(project["id"])


def test_valid_project_idea_keeps_analysis_and_workflow_available(monkeypatch):
    create_response = client.post(
        "/api/projects",
        json={
            "name": "Valid Project",
            "idea": "Build a task management app for remote teams with task tracking and reminders.",
        },
    )
    assert create_response.status_code == 201
    project_id = create_response.json()["id"]

    workflow_calls = []

    def run_workflow(project_id, clarifications, callback):
        workflow_calls.append((project_id, clarifications))

    monkeypatch.setattr(routes.orchestrator, "run_full_workflow", run_workflow)
    monkeypatch.setattr(routes.llm_service, "require_available_model", lambda: None)

    try:
        analysis_response = client.post(f"/api/projects/{project_id}/analyze")
        assert analysis_response.status_code == 200
        assert analysis_response.json()["clarification_questions"]

        execute_response = client.post(
            f"/api/projects/{project_id}/execute",
            json={"clarifications": {"Q1": "Task tracking and reminders"}},
        )
        assert execute_response.status_code == 200
        assert execute_response.json()["status"] == "running"
        assert workflow_calls == [
            (project_id, {"Q1": "Task tracking and reminders"})
        ]
    finally:
        ProjectRepository.delete(project_id)


def test_available_models_endpoint_returns_ollama_metadata(monkeypatch):
    init_db()
    installed_models = [
        {
            "name": "granite:2b",
            "size": 1_234_567,
            "details": {"family": "granite", "parameter_size": "2.0B"},
        }
    ]
    monkeypatch.setattr(
        routes.llm_service,
        "list_available_models",
        lambda: installed_models,
    )

    response = client.get("/api/settings/models")

    assert response.status_code == 200
    data = response.json()
    assert data["models"] == installed_models
    assert data["available_models"] == ["granite:2b"]
    assert data["connection_status"] == "model_unavailable"


def test_model_selection_requires_installed_model_and_persists_choice(monkeypatch):
    init_db()
    previous_model = routes.llm_service.model
    previous_saved_model = AppSettingsRepository.get_selected_model()
    installed_models = [{"name": "granite:2b", "details": {"family": "granite"}}]
    monkeypatch.setattr(
        routes.llm_service,
        "list_available_models",
        lambda: installed_models,
    )

    try:
        rejected = client.post(
            "/api/settings/model",
            json={"model": "not-installed:latest"},
        )
        assert rejected.status_code == 422
        assert routes.llm_service.model == previous_model

        selected = client.post(
            "/api/settings/model",
            json={"model": "granite:2b"},
        )
        assert selected.status_code == 200
        assert selected.json()["model"] == "granite:2b"
        assert AppSettingsRepository.get_selected_model() == "granite:2b"
        assert routes.orchestrator.req_agent.llm is routes.llm_service
        assert routes.orchestrator.plan_agent.llm is routes.llm_service
        assert routes.orchestrator.design_agent.llm is routes.llm_service
        assert routes.orchestrator.manager_agent.llm is routes.llm_service
    finally:
        routes.llm_service.model = previous_model
        if previous_saved_model:
            AppSettingsRepository.set_selected_model(previous_saved_model)
        else:
            AppSettingsRepository.clear_selected_model()


def test_connection_test_reports_disconnected_ollama(monkeypatch):
    def raise_connection_error():
        raise OllamaConnectionError(
            "Cannot connect to Ollama. Start Ollama Desktop and try again."
        )

    monkeypatch.setattr(
        routes.llm_service,
        "list_available_models",
        raise_connection_error,
    )

    response = client.get("/api/settings/model/test")

    assert response.status_code == 200
    data = response.json()
    assert data["connection_status"] == "disconnected"
    assert "Start Ollama Desktop" in data["message"]


def test_model_selection_reports_ollama_connection_failure(monkeypatch):
    previous_model = routes.llm_service.model

    def raise_connection_error():
        raise OllamaConnectionError("Ollama Desktop is not running.")

    monkeypatch.setattr(
        routes.llm_service,
        "list_available_models",
        raise_connection_error,
    )

    response = client.post(
        "/api/settings/model",
        json={"model": "granite:2b"},
    )

    assert response.status_code == 503
    assert response.json()["detail"] == "Ollama Desktop is not running."
    assert routes.llm_service.model == previous_model


def test_workflow_does_not_start_without_an_installed_model(monkeypatch):
    init_db()
    project = ProjectRepository.create(
        name="Workflow Model Check",
        idea="Build a task management app for remote teams with task tracking and reminders.",
    )
    workflow_calls = []

    def reject_unavailable_model():
        raise OllamaModelUnavailableError(
            "Select an installed Ollama model in Settings."
        )

    monkeypatch.setattr(
        routes.llm_service,
        "require_available_model",
        reject_unavailable_model,
    )
    monkeypatch.setattr(
        routes.orchestrator,
        "run_full_workflow",
        lambda *args, **kwargs: workflow_calls.append(True),
    )

    try:
        response = client.post(f"/api/projects/{project['id']}/execute", json={})
        assert response.status_code == 503
        assert response.json()["detail"] == "Select an installed Ollama model in Settings."
        assert workflow_calls == []
    finally:
        ProjectRepository.delete(project["id"])
