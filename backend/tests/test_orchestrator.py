from unittest.mock import MagicMock
from backend.core.orchestrator import MultiAgentOrchestrator
from backend.database.models import ProjectRepository, DocumentRepository
from backend.schemas.requirement_schema import RequirementDocument, Requirement, Actor
from backend.schemas.usecase_schema import UseCaseDocument, UseCaseSpec
from backend.schemas.planning_schema import PlanningDocument, Task, Milestone, RiskItem
from backend.schemas.design_schema import DesignDocument, Component, ApiEndpoint, DatabaseEntity, DatabaseColumn
from backend.schemas.manager_schema import ManagerValidationReport, RequirementCoverage


def test_orchestrator_full_workflow_with_mocked_llm():
    # Setup mock LLM that returns proper schemas
    mock_llm = MagicMock()

    mock_srs = RequirementDocument(
        project_overview="Hospital system",
        problem_statement="Manual records",
        project_objectives=["Digitize records"],
        project_scope="Clinic scope",
        actors=[Actor(name="Doctor", description="Treats patients")],
        functional_requirements=[
            Requirement(
                id="FR-001",
                title="Patient Registration",
                description="Register patients",
                priority="Must",
                acceptance_criteria=["Save patient"],
                source="user_input",
                confirmation_required=False,
            )
        ],
        non_functional_requirements=[],
        assumptions=[],
        constraints=[],
        dependencies=[],
        open_questions=[],
    )

    mock_use_cases = UseCaseDocument(
        overview="Use case modeling for hospital portal",
        actors_summary=["Doctor"],
        use_cases=[
            UseCaseSpec(
                id="UC-001",
                title="Register Patient",
                primary_actor="Doctor",
                related_requirements=["FR-001"],
                main_flow=["Enter patient details", "Save record"],
            )
        ],
        mermaid_use_case_diagram="flowchart LR\n  Doctor --> UC1([UC-001: Register Patient])",
    )

    mock_plan = PlanningDocument(
        project_summary="Plan",
        wbs_summary="WBS",
        tasks=[
            Task(
                id="TASK-001",
                name="Patient Module",
                description="Build registration",
                related_requirement_ids=["FR-001"],
                estimated_duration="3 days",
                dependencies=[],
                suggested_responsibility="Backend",
                priority="High",
            )
        ],
        milestones=[],
        project_timeline="1 month",
        resource_allocation=[],
        risk_matrix=[],
        project_deliverables=[],
        estimation_assumptions=[],
    )

    mock_design = DesignDocument(
        hld_architecture_summary="Clean Architecture",
        major_components=[Component(name="Patient Service", responsibility="Registration")],
        component_communication="REST",
        data_flows=[],
        external_integrations=[],
        lld_module_breakdown=[],
        api_endpoints=[
            ApiEndpoint(
                method="POST",
                path="/patients",
                summary="Register patient",
                request_payload="{}",
                response_payload="{}",
            )
        ],
        database_entities=[
            DatabaseEntity(
                table_name="patients",
                description="Patients table",
                columns=[DatabaseColumn(name="id", data_type="INTEGER", is_primary_key=True)],
            )
        ],
        database_relationships_summary="None",
        tech_stack=[],
        mermaid_architecture_diagram="graph TD\n  Client-->Server",
        mermaid_er_diagram="erDiagram\n  PATIENT {\n    int id\n  }",
        design_recommendations=[],
    )

    mock_report = ManagerValidationReport(
        overall_status="Approved",
        validation_score=95,
        summary="Consistent across all artifacts",
        coverage_analysis=[
            RequirementCoverage(
                requirement_id="FR-001",
                covered_in_planning=True,
                covered_in_design=True,
                details="Fully mapped",
            )
        ],
        identified_issues=[],
        consistency_checks=["All FRs covered"],
        contradictions_detected=[],
        recommendations_for_improvement=[],
        human_approval_required=False,
        approval_notes="Approved",
    )

    # Configure mock responses in sequence: SRS, UseCases, Plan, Design, Manager Report
    mock_llm.generate_structured.side_effect = [
        mock_srs,
        mock_use_cases,
        mock_plan,
        mock_design,
        mock_report,
    ]

    orchestrator = MultiAgentOrchestrator(llm_service=mock_llm)

    # Create test project
    proj = ProjectRepository.create(
        name="Mock Workflow Project",
        idea="Build a hospital patient portal",
    )
    proj_id = proj["id"]

    progress_events = []
    def callback(agent_name, status, pct, step):
        progress_events.append((agent_name, status, pct))

    # Run full workflow
    result = orchestrator.run_full_workflow(
        project_id=proj_id,
        clarifications={"Q1": "Web based"},
        callback=callback,
    )

    assert result["status"] == "completed"
    assert len(progress_events) >= 4  # All 4 agents reported progress

    # Verify documents persisted
    docs = DocumentRepository.get_all_for_project(proj_id)
    assert "srs" in docs
    assert "use_cases" in docs
    assert "plan" in docs
    assert "design" in docs
    assert "manager_report" in docs

    # Verify markdown was formatted
    assert "# Software Requirements Specification" in docs["srs"]["markdown"]
    assert "# Use Case Specifications" in docs["use_cases"]["markdown"]
    assert "# Project Execution Plan" in docs["plan"]["markdown"]
    assert "# Technical Design Document" in docs["design"]["markdown"]
    assert "# Manager Validation" in docs["manager_report"]["markdown"]

    ProjectRepository.delete(proj_id)
