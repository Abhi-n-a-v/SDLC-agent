import pytest
from backend.schemas.clarification_schema import PromptAnalysis, ClarificationQuestion, AISuggestion
from backend.schemas.requirement_schema import RequirementDocument, Requirement, Actor
from backend.schemas.planning_schema import PlanningDocument, Task, Milestone, RiskItem
from backend.schemas.design_schema import DesignDocument, Component, ApiEndpoint, DatabaseEntity, DatabaseColumn
from backend.schemas.manager_schema import ManagerValidationReport, ValidationIssue, RequirementCoverage
from backend.schemas.usecase_schema import UseCaseDocument, UseCaseSpec


def test_clarification_schema():
    analysis = PromptAnalysis(
        project_summary="A library system",
        domain="Education & Books",
        clarification_questions=[
            ClarificationQuestion(
                id="Q1",
                question="What is the borrowing period?",
                recommended_answer="14 days",
                options=["7 days", "14 days", "30 days"],
            )
        ],
        suggestions=[
            AISuggestion(
                id="S1",
                title="Add a Caching Layer",
                description="Cache popular books",
                icon="trend",
            )
        ],
        assumptions=["Desktop users"],
        detected_constraints=["Offline capable"],
    )
    assert analysis.domain == "Education & Books"
    assert len(analysis.clarification_questions) == 1
    assert analysis.suggestions[0].title == "Add a Caching Layer"


def test_requirement_document_schema():
    doc = RequirementDocument(
        project_overview="Library system",
        problem_statement="Manual tracking is prone to errors",
        project_objectives=["Automate borrowing"],
        project_scope="Complete inventory",
        actors=[Actor(name="Librarian", description="Manages catalog")],
        functional_requirements=[
            Requirement(
                id="FR-001",
                title="Manage Books",
                description="Add and edit books",
                priority="Must",
                acceptance_criteria=["Can add book"],
                source="user_input",
                confirmation_required=False,
            )
        ],
        non_functional_requirements=[
            Requirement(
                id="NFR-001",
                title="Response Time",
                description="Under 500ms",
                priority="Should",
                acceptance_criteria=["Query executes in <500ms"],
                source="recommendation",
                confirmation_required=True,
            )
        ],
        assumptions=["Modern hardware"],
        constraints=["Local database"],
        dependencies=["Python 3.10"],
        open_questions=["Is barcode scanner supported?"],
    )
    assert doc.functional_requirements[0].id == "FR-001"
    assert doc.actors[0].name == "Librarian"


def test_planning_document_schema():
    plan = PlanningDocument(
        project_summary="Plan for Library System",
        wbs_summary="3 main sprints",
        tasks=[
            Task(
                id="TASK-001",
                name="Setup SQLite Database",
                description="Create tables",
                related_requirement_ids=["FR-001"],
                estimated_duration="2 days",
                dependencies=[],
                suggested_responsibility="Backend Dev",
                priority="High",
            )
        ],
        milestones=[
            Milestone(
                id="M-1",
                title="Core MVP",
                target_timeline="Week 4",
                deliverables=["Catalog module"],
            )
        ],
        project_timeline="8 weeks",
        risk_matrix=[
            RiskItem(
                id="R-1",
                risk="Data corruption",
                severity="High",
                probability="Low",
                mitigation_strategy="Daily automated SQLite backup",
            )
        ],
        project_deliverables=["Source code", "Documentation"],
    )
    assert plan.tasks[0].id == "TASK-001"
    assert "FR-001" in plan.tasks[0].related_requirement_ids


def test_design_document_schema():
    design = DesignDocument(
        hld_architecture_summary="Modular architecture",
        major_components=[
            Component(
                name="Catalog Service",
                responsibility="Manages books",
                technologies=["FastAPI", "SQLite"],
            )
        ],
        component_communication="REST API",
        data_flows=[],
        external_integrations=[],
        lld_module_breakdown=[],
        api_endpoints=[
            ApiEndpoint(
                method="GET",
                path="/books",
                summary="List books",
                request_payload="None",
                response_payload="Array of books",
            )
        ],
        database_entities=[
            DatabaseEntity(
                table_name="books",
                description="Stores book items",
                columns=[
                    DatabaseColumn(name="id", data_type="INTEGER", is_primary_key=True),
                    DatabaseColumn(name="title", data_type="TEXT"),
                ],
            )
        ],
        database_relationships_summary="Single table for MVP",
        tech_stack=[],
        mermaid_architecture_diagram="graph TD\n  Client-->Server",
        mermaid_er_diagram="erDiagram\n  BOOK {\n    string title\n  }",
    )
    assert design.api_endpoints[0].method == "GET"
    assert design.database_entities[0].table_name == "books"


def test_manager_report_schema():
    report = ManagerValidationReport(
        overall_status="Approved",
        validation_score=92,
        summary="High quality alignment between SRS and Design.",
        coverage_analysis=[
            RequirementCoverage(
                requirement_id="FR-001",
                covered_in_planning=True,
                covered_in_design=True,
                details="Mapped to TASK-001 and /books API",
            )
        ],
        identified_issues=[],
        consistency_checks=["Terminology consistent", "All FRs covered"],
        contradictions_detected=[],
        recommendations_for_improvement=["Add index on books.isbn"],
        human_approval_required=False,
        approval_notes="Ready for implementation",
    )
    assert report.validation_score == 92
    assert report.overall_status == "Approved"


def test_resilient_schema_normalizers():
    # Test RequirementDocument normalizer with string/dict variants from small local LLMs
    req_doc = RequirementDocument.model_validate({
        "project_overview": "CRM App",
        "stakeholders": ["Sales Rep"],
        "actors": [{"role": "Admin", "responsibility": "Manage system"}],
        "functional_requirements": [
            {"FR-001": "Lead Capture", "description": "Capture leads", "priority": "High"}
        ],
        "business_rules": [{"BR-001": "Only admins delete leads"}],
        "assumptions": "Single tenant",
    })
    assert req_doc.functional_requirements[0].id == "FR-001"
    assert req_doc.functional_requirements[0].priority == "Must"
    assert req_doc.business_rules[0].id == "BR-001"
    assert req_doc.assumptions == ["Single tenant"]

    # Test PlanningDocument normalizer with dict/string variants
    plan = PlanningDocument.model_validate({
        "project_summary": "CRM Plan",
        "resource_allocation": {"Backend Dev": 2},
        "risk_matrix": {"FR-001": {"impact": "High", "likelihood": "Low"}},
        "project_deliverables": [{"title": "CRM MVP"}],
        "estimation_assumptions": "3 engineers full-time",
    })
    assert len(plan.resource_allocation) == 1
    assert plan.resource_allocation[0].count == 2
    assert plan.risk_matrix[0].severity == "High"
    assert plan.project_deliverables == ["CRM MVP"]

    # Test ManagerValidationReport normalizer with dict coverage_analysis and string score
    mgr = ManagerValidationReport.model_validate({
        "overall_status": "Approved",
        "validation_score": "88/100",
        "coverage_analysis": {"FR-001": "100%"},
        "consistency_checks": "All consistent",
    })
    assert mgr.validation_score == 88
    assert mgr.coverage_analysis[0].requirement_id == "FR-001"


def test_dict_string_coercion_and_use_case_schema():
    # Ensure dict values for prose fields become clean text, never "{'title': ...}"
    srs = RequirementDocument.model_validate({
        "project_overview": {"title": "CRM System", "description": "Manages leads and contacts."},
        "project_scope": {"title": "Project Scope", "description": "Includes web dashboard and REST API."},
    })
    assert "{" not in srs.project_overview
    assert "Manages leads and contacts." in srs.project_overview
    assert srs.project_scope == "Includes web dashboard and REST API."

    uc_doc = UseCaseDocument.model_validate({
        "overview": {"description": "Behavioral UML modeling"},
        "actors_summary": ["Sales Rep", "Admin"],
        "use_cases": [
            {
                "id": "UC-001",
                "title": "Capture Lead",
                "primary_actor": "Sales Rep",
                "related_requirements": ["FR-001"],
                "preconditions": "User is logged in",
                "main_flow": ["Open lead form", "Submit lead"],
                "postconditions": ["Lead saved in DB"],
            }
        ],
        "mermaid_use_case_diagram": "flowchart LR\n  SalesRep --> UC1([UC-001: Capture Lead])",
    })
    assert uc_doc.overview == "Behavioral UML modeling"
    assert uc_doc.use_cases[0].preconditions == ["User is logged in"]


