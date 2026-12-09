import pytest
from backend.database.database import init_db
from backend.database.models import (
    AppSettingsRepository,
    ProjectRepository,
    ClarificationRepository,
    DocumentRepository,
    ExecutionRepository,
)


@pytest.fixture(autouse=True)
def setup_database():
    init_db()


def test_project_crud():
    proj = ProjectRepository.create(
        name="Test Inventory System",
        idea="Build an offline inventory tracker",
        preferred_stack="FastAPI + React",
        budget="$10,000",
        timeline="2 months",
    )
    assert proj["name"] == "Test Inventory System"
    proj_id = proj["id"]

    fetched = ProjectRepository.get_by_id(proj_id)
    assert fetched is not None
    assert fetched["idea"] == "Build an offline inventory tracker"

    ProjectRepository.update_status(proj_id, "running")
    updated = ProjectRepository.get_by_id(proj_id)
    assert updated["status"] == "running"

    deleted = ProjectRepository.delete(proj_id)
    assert deleted is True
    assert ProjectRepository.get_by_id(proj_id) is None


def test_clarifications_and_documents_persistence():
    proj = ProjectRepository.create(
        name="Clarification Test",
        idea="Test Idea",
    )
    proj_id = proj["id"]

    # Save clarifications
    analysis = {
        "project_summary": "Test Summary",
        "domain": "Testing",
        "clarification_questions": [],
    }
    ClarificationRepository.save(proj_id, analysis, {"Q1": "Answer 1"})
    clarif = ClarificationRepository.get(proj_id)
    assert clarif["user_answers"]["Q1"] == "Answer 1"

    # Save documents
    DocumentRepository.save(proj_id, "srs", {"overview": "SRS Overview"}, "# Markdown SRS")
    all_docs = DocumentRepository.get_all_for_project(proj_id)
    assert "srs" in all_docs
    assert all_docs["srs"]["markdown"] == "# Markdown SRS"

    # Record agent execution
    ExecutionRepository.record(proj_id, "Requirement Agent", "completed", 100, "Done")
    executions = ExecutionRepository.get_latest(proj_id)
    assert len(executions) >= 1
    assert executions[0]["agent_name"] == "Requirement Agent"

    # Cleanup
    ProjectRepository.delete(proj_id)


def test_selected_model_setting_persists():
    previous_model = AppSettingsRepository.get_selected_model()

    try:
        AppSettingsRepository.set_selected_model("granite:2b")
        assert AppSettingsRepository.get_selected_model() == "granite:2b"
    finally:
        if previous_model:
            AppSettingsRepository.set_selected_model(previous_model)
        else:
            AppSettingsRepository.clear_selected_model()
