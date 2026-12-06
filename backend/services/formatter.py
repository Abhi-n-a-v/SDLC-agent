import re
from typing import Any, Dict
from backend.schemas.requirement_schema import RequirementDocument
from backend.schemas.usecase_schema import UseCaseDocument
from backend.schemas.planning_schema import PlanningDocument
from backend.schemas.design_schema import DesignDocument
from backend.schemas.manager_schema import ManagerValidationReport


def _clean_mermaid(diagram: str) -> str:
    """Strips accidental markdown code fences inside Mermaid strings."""
    s = (diagram or "").strip()
    s = re.sub(r"^```(?:mermaid)?\s*", "", s, flags=re.IGNORECASE)
    s = re.sub(r"\s*```$", "", s)
    return s.strip()


class MarkdownFormatter:
    @staticmethod
    def format_srs(srs: RequirementDocument) -> str:
        md = []
        md.append(f"# Software Requirements Specification (SRS)\n")
        md.append(f"## 1. Project Overview\n{srs.project_overview}\n")
        md.append(f"## 2. Problem Statement\n{srs.problem_statement}\n")

        md.append(f"## 3. Project Objectives")
        for obj in srs.project_objectives:
            md.append(f"- {obj}")
        md.append("")

        scope_text = srs.project_scope.strip() if srs.project_scope else ""
        if not scope_text:
            scope_text = srs.project_overview
        md.append(f"## 4. Project Scope\n{scope_text}\n")

        md.append(f"## 5. Stakeholders & Actors")
        if srs.stakeholders:
            md.append("### Stakeholders")
            for s in srs.stakeholders:
                md.append(f"- **{s.name}** ({s.role}): {s.interest}")
            md.append("")

        md.append("### System Actors")
        for a in srs.actors:
            md.append(f"- **{a.name}**: {a.description}")
        md.append("")

        md.append(f"## 6. Functional Requirements")
        for req in srs.functional_requirements:
            md.append(f"### {req.id}: {req.title}")
            md.append(f"- **Priority:** `{req.priority}` | **Source:** `{req.source}` | **Requires Confirmation:** `{req.confirmation_required}`")
            md.append(f"- **Description:** {req.description}")
            if req.acceptance_criteria:
                md.append(f"- **Acceptance Criteria:**")
                for ac in req.acceptance_criteria:
                    md.append(f"  - [ ] {ac}")
            md.append("")

        md.append(f"## 7. Non-Functional Requirements")
        for req in srs.non_functional_requirements:
            md.append(f"### {req.id}: {req.title}")
            md.append(f"- **Priority:** `{req.priority}` | **Source:** `{req.source}`")
            md.append(f"- **Description:** {req.description}")
            if req.acceptance_criteria:
                md.append(f"- **Verification Criteria:**")
                for ac in req.acceptance_criteria:
                    md.append(f"  - [ ] {ac}")
            md.append("")

        if srs.business_rules:
            md.append(f"## 8. Business Rules")
            for br in srs.business_rules:
                md.append(f"- **{br.id}**: {br.rule}")
            md.append("")

        md.append(f"## 9. Assumptions, Constraints & Dependencies")
        if srs.assumptions:
            md.append(f"### Assumptions")
            for item in srs.assumptions:
                md.append(f"- {item}")
            md.append("")
        if srs.constraints:
            md.append(f"### Constraints")
            for item in srs.constraints:
                md.append(f"- {item}")
            md.append("")
        if srs.dependencies:
            md.append(f"### Dependencies")
            for item in srs.dependencies:
                md.append(f"- {item}")
            md.append("")

        if srs.open_questions:
            md.append(f"## 10. Open Questions & Clarifications Needed")
            for q in srs.open_questions:
                md.append(f"- ❓ {q}")
            md.append("")

        return "\n".join(md)

    @staticmethod
    def format_plan(plan: PlanningDocument) -> str:
        md = []
        md.append(f"# Project Execution Plan\n")
        md.append(f"## 1. Project Summary & Work Breakdown Structure\n{plan.project_summary}\n")
        md.append(f"**WBS Summary:** {plan.wbs_summary}\n")

        md.append(f"## 2. Work Breakdown Structure (Tasks & Activities)")
        md.append("| Task ID | Task Name | Related Reqs | Duration | Dependencies | Responsibility | Priority |")
        md.append("|---|---|---|---|---|---|---|")
        for t in plan.tasks:
            reqs = ", ".join(t.related_requirement_ids) if t.related_requirement_ids else "None"
            deps = ", ".join(t.dependencies) if t.dependencies else "None"
            md.append(f"| `{t.id}` | **{t.name}** | {reqs} | {t.estimated_duration} | {deps} | {t.suggested_responsibility} | `{t.priority}` |")
        md.append("")

        md.append(f"### Detailed Task Descriptions")
        for t in plan.tasks:
            md.append(f"#### {t.id} - {t.name}")
            md.append(f"{t.description}\n")

        md.append(f"## 3. Milestones & Release Schedule")
        for m in plan.milestones:
            md.append(f"### 🚩 Milestone {m.id}: {m.title} ({m.target_timeline})")
            for deliv in m.deliverables:
                md.append(f"- Deliverable: {deliv}")
            md.append("")

        md.append(f"## 4. Timeline Overview\n{plan.project_timeline}\n")

        md.append(f"## 5. Resource Allocation")
        for res in plan.resource_allocation:
            skills = ", ".join(res.skills) if res.skills else "General"
            md.append(f"- **{res.role}** (Count: {res.count}) — Key Skills: {skills}")
        md.append("")

        md.append(f"## 6. Risk Matrix & Mitigation Strategies")
        md.append("| Risk ID | Identified Risk | Severity | Probability | Mitigation Strategy |")
        md.append("|---|---|---|---|---|")
        for r in plan.risk_matrix:
            md.append(f"| `{r.id}` | {r.risk} | `{r.severity}` | `{r.probability}` | {r.mitigation_strategy} |")
        md.append("")

        md.append(f"## 7. Project Deliverables")
        for d in plan.project_deliverables:
            md.append(f"- 📦 {d}")
        md.append("")

        if plan.estimation_assumptions:
            md.append(f"## 8. Estimation Assumptions")
            for ea in plan.estimation_assumptions:
                md.append(f"- {ea}")
            md.append("")

        return "\n".join(md)

    @staticmethod
    def format_design(design: DesignDocument) -> str:
        md = []
        md.append(f"# Technical Design Document\n")
        md.append(f"## 1. High-Level Design (HLD)\n")
        md.append(f"### System Architecture Overview\n{design.hld_architecture_summary}\n")

        if design.mermaid_architecture_diagram:
            md.append("### Architecture Diagram\n```mermaid")
            md.append(_clean_mermaid(design.mermaid_architecture_diagram))
            md.append("```\n")

        md.append(f"### Major System Components")
        for comp in design.major_components:
            techs = ", ".join(comp.technologies) if comp.technologies else "Standard"
            deps = ", ".join(comp.dependencies) if comp.dependencies else "None"
            md.append(f"#### {comp.name}")
            md.append(f"- **Responsibility:** {comp.responsibility}")
            md.append(f"- **Technologies:** {techs}")
            md.append(f"- **Dependencies:** {deps}\n")

        md.append(f"### Component Communication & Interaction\n{design.component_communication}\n")

        if design.data_flows:
            md.append("### Primary Data Flows")
            for df in design.data_flows:
                md.append(f"{df.step_number}. **{df.from_component}** ➔ **{df.to_component}**: {df.description}")
            md.append("")

        if design.external_integrations:
            md.append("### External Integrations")
            for ext in design.external_integrations:
                md.append(f"- {ext}")
            md.append("")

        md.append(f"## 2. Low-Level Design (LLD)\n")
        md.append(f"### REST API Specifications")
        for api in design.api_endpoints:
            codes = ", ".join(str(c) for c in api.status_codes)
            md.append(f"#### `{api.method}` {api.path}")
            md.append(f"**Summary:** {api.summary}")
            md.append(f"- **Request Payload:** `{api.request_payload}`")
            md.append(f"- **Response Payload:** `{api.response_payload}`")
            md.append(f"- **Status Codes:** `{codes}`\n")

        md.append(f"## 3. Database Design\n")
        md.append(f"{design.database_relationships_summary}\n")

        if design.mermaid_er_diagram:
            md.append("### Entity-Relationship Diagram\n```mermaid")
            md.append(_clean_mermaid(design.mermaid_er_diagram))
            md.append("```\n")

        for ent in design.database_entities:
            md.append(f"### Table: `{ent.table_name}`")
            md.append(f"*{ent.description}*")
            md.append("| Column | Data Type | Primary Key | Foreign Key | References | Constraints |")
            md.append("|---|---|---|---|---|---|")
            for col in ent.columns:
                pk = "✓" if col.is_primary_key else ""
                fk = "✓" if col.is_foreign_key else ""
                md.append(f"| `{col.name}` | `{col.data_type}` | {pk} | {fk} | {col.references} | {col.constraints} |")
            md.append("")

        md.append(f"## 4. Recommended Technology Stack")
        for ts in design.tech_stack:
            md.append(f"### {ts.category}: {ts.technology}")
            md.append(f"- **Justification:** {ts.justification}\n")

        if design.design_recommendations:
            md.append("## 5. Architectural Recommendations")
            for rec in design.design_recommendations:
                md.append(f"- 💡 {rec}")
            md.append("")

        return "\n".join(md)

    @staticmethod
    def format_manager_report(report: ManagerValidationReport) -> str:
        md = []
        md.append(f"# Manager Validation & Consistency Report\n")
        md.append(f"**Status:** `{report.overall_status}` | **Validation Score:** `{report.validation_score}/100`\n")
        md.append(f"## Executive Summary\n{report.summary}\n")

        md.append("## 1. Requirement Coverage Analysis")
        md.append("| Requirement ID | Covered in Plan | Covered in Design | Status / Details |")
        md.append("|---|---|---|---|")
        for cov in report.coverage_analysis:
            p = "✓" if cov.covered_in_planning else "✗"
            d = "✓" if cov.covered_in_design else "✗"
            md.append(f"| `{cov.requirement_id}` | {p} | {d} | {cov.details} |")
        md.append("")

        md.append("## 2. Identified Issues & Inconsistencies")
        if report.identified_issues:
            for issue in report.identified_issues:
                badge = {"Critical": "🔴 CRITICAL", "Warning": "⚠️ WARNING", "Info": "ℹ️ INFO"}.get(issue.severity, issue.severity)
                md.append(f"### {badge} [{issue.category}] {issue.message}")
                if issue.affected_items:
                    md.append(f"- **Affected Items:** {', '.join(issue.affected_items)}")
                md.append(f"- **Recommended Action:** {issue.recommended_action}\n")
        else:
            md.append("No critical inconsistencies or gaps identified.\n")

        md.append("## 3. Consistency Checks Verified")
        for check in report.consistency_checks:
            md.append(f"- ✅ {check}")
        md.append("")

        if report.contradictions_detected:
            md.append("## 4. Contradictions Detected")
            for c in report.contradictions_detected:
                md.append(f"- ❌ {c}")
            md.append("")

        md.append("## 5. Recommendations for Improvement")
        for rec in report.recommendations_for_improvement:
            md.append(f"- 📌 {rec}")
        md.append("")

        md.append(f"## 6. Human Approval Status")
        approval_str = "REQUIRED before production transition" if report.human_approval_required else "NOT REQUIRED (Safe to proceed)"
        md.append(f"**Human Approval:** {approval_str}")
        md.append(f"**Auditor Notes:** {report.approval_notes}\n")

        return "\n".join(md)

    @staticmethod
    def format_use_cases(uc_doc: UseCaseDocument) -> str:
        md = []
        md.append("# Use Case Specifications & UML Diagrams\n")
        if uc_doc.overview:
            md.append(f"## 1. Modeling Overview\n{uc_doc.overview}\n")

        if uc_doc.actors_summary:
            md.append("## 2. System Actors")
            for actor in uc_doc.actors_summary:
                md.append(f"- **{actor}**")
            md.append("")

        if uc_doc.mermaid_use_case_diagram:
            md.append("## 3. UML Use Case Diagram\n```mermaid")
            md.append(_clean_mermaid(uc_doc.mermaid_use_case_diagram))
            md.append("```\n")

        md.append("## 4. Detailed Use Case Specifications")
        for uc in uc_doc.use_cases:
            reqs = ", ".join(uc.related_requirements) if uc.related_requirements else "General"
            md.append(f"### {uc.id}: {uc.title}")
            md.append(f"- **Primary Actor:** `{uc.primary_actor}` | **Related Requirements:** `{reqs}`")
            if uc.preconditions:
                md.append("- **Preconditions:**")
                for pre in uc.preconditions:
                    md.append(f"  - {pre}")
            if uc.main_flow:
                md.append("- **Main Flow:**")
                for idx, step in enumerate(uc.main_flow, 1):
                    md.append(f"  {idx}. {step}")
            if uc.alternative_flows:
                md.append("- **Alternative / Exception Flows:**")
                for alt in uc.alternative_flows:
                    md.append(f"  - {alt}")
            if uc.postconditions:
                md.append("- **Postconditions:**")
                for post in uc.postconditions:
                    md.append(f"  - {post}")
            md.append("")

        if uc_doc.mermaid_sequence_diagram:
            md.append("## 5. Primary Workflow Sequence Diagram\n```mermaid")
            md.append(_clean_mermaid(uc_doc.mermaid_sequence_diagram))
            md.append("```\n")

        if uc_doc.mermaid_activity_diagram:
            md.append("## 6. Core Process Activity Diagram\n```mermaid")
            md.append(_clean_mermaid(uc_doc.mermaid_activity_diagram))
            md.append("```\n")

        return "\n".join(md)
