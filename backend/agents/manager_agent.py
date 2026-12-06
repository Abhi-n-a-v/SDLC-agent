import json
import logging
from typing import Callable, List, Optional

from backend.core.llm_service import LLMService
from backend.schemas.design_schema import DesignDocument
from backend.schemas.manager_schema import (
    ManagerValidationReport,
    RequirementCoverage,
    ValidationIssue,
)
from backend.schemas.planning_schema import PlanningDocument
from backend.schemas.requirement_schema import RequirementDocument

logger = logging.getLogger("sdlc_agent.agents.manager")


class ManagerAgent:
    """
    Central Quality Assurance, Validation, and Consistency Auditor.
    Checks cross-document alignment between SRS, Project Plan, and Technical Design.
    """

    def __init__(self, llm_service: Optional[LLMService] = None):
        self.llm = llm_service or LLMService()

    def validate_workflow_outputs(
        self,
        srs: RequirementDocument,
        plan: PlanningDocument,
        design: DesignDocument,
        progress_callback: Optional[Callable[[int], None]] = None,
    ) -> ManagerValidationReport:
        """
        Performs fast deterministic cross-checks combined with a concise LLM semantic audit
        to produce the final ManagerValidationReport.
        """
        all_fr_ids = {req.id for req in srs.functional_requirements}

        planned_fr_ids = set()
        for task in plan.tasks:
            for rid in task.related_requirement_ids:
                planned_fr_ids.add(rid)

        unplanned_frs = all_fr_ids - planned_fr_ids
        unmapped_tasks = [
            task.id
            for task in plan.tasks
            if not task.related_requirement_ids
            or any(rid not in all_fr_ids for rid in task.related_requirement_ids)
        ]

        design_corpus = " ".join(
            [c.name + " " + c.responsibility for c in design.major_components]
            + [e.summary + " " + e.path for e in design.api_endpoints]
            + [ent.table_name + " " + ent.description for ent in design.database_entities]
        ).lower()

        coverage_data: List[RequirementCoverage] = []
        for req in srs.functional_requirements:
            is_planned = req.id in planned_fr_ids
            keywords = [w.lower() for w in req.title.split() if len(w) > 3]
            is_designed = any(kw in design_corpus for kw in keywords) if keywords else bool(design.major_components)
            coverage_data.append(
                RequirementCoverage(
                    requirement_id=req.id,
                    covered_in_planning=is_planned,
                    covered_in_design=is_designed,
                    details=f"{req.title}: planned={is_planned}, designed={is_designed}",
                )
            )

        system_prompt = """You are a Chief Software Quality Auditor.
Audit the SRS, Project Plan, and Technical Design summary for consistency, coverage, and contradictions.
Keep text concise. Return ONLY valid JSON matching:
{"overall_status":"Approved|Approved with Recommendations|Requires Clarification|Rejected","validation_score":88,"summary":"...","identified_issues":[{"severity":"Warning|Info|Critical","category":"Coverage|Consistency|Constraint|Traceability|Feasibility","message":"...","affected_items":["..."],"recommended_action":"..."}],"consistency_checks":["..."],"contradictions_detected":[],"recommendations_for_improvement":["..."],"human_approval_required":false,"approval_notes":"..."}"""

        summary_payload = {
            "frs": [{"id": r.id, "title": r.title} for r in srs.functional_requirements],
            "nfrs": [r.title for r in srs.non_functional_requirements],
            "open_questions": srs.open_questions[:4],
            "tasks": [{"id": t.id, "name": t.name, "reqs": t.related_requirement_ids} for t in plan.tasks[:8]],
            "components": [c.name for c in design.major_components],
            "endpoints": [f"{e.method} {e.path}" for e in design.api_endpoints],
            "entities": [e.table_name for e in design.database_entities],
            "tech": [f"{t.category}:{t.technology}" for t in design.tech_stack],
            "unplanned_frs": list(unplanned_frs),
            "unmapped_tasks": unmapped_tasks,
        }

        user_prompt = (
            f"PROJECT: {srs.project_overview[:250]}\n"
            f"ARTIFACTS: {json.dumps(summary_payload, separators=(',', ':'))}\n"
            f"Generate the concise ManagerValidationReport JSON."
        )

        report = self.llm.generate_structured(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            schema_class=ManagerValidationReport,
            temperature=0.1,
            max_tokens=650,
            progress_callback=progress_callback,
        )

        if not report.coverage_analysis:
            report.coverage_analysis = coverage_data

        if unplanned_frs and not any(
            "unplanned" in issue.message.lower() or "coverage" in issue.category.lower()
            for issue in report.identified_issues
        ):
            report.identified_issues.append(
                ValidationIssue(
                    severity="Warning",
                    category="Coverage",
                    message=f"Requirements {sorted(unplanned_frs)} lack explicit task links in the project plan.",
                    affected_items=sorted(unplanned_frs),
                    recommended_action="Map missing requirements to implementation tasks in the project plan.",
                )
            )

        return report
