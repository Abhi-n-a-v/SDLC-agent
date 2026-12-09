import json
import logging
from typing import Any, Callable, Dict, Optional

from backend.core.llm_service import LLMService
from backend.schemas.planning_schema import PlanningDocument
from backend.schemas.requirement_schema import RequirementDocument

logger = logging.getLogger("sdlc_agent.agents.planning")


class PlanningAgent:
    """
    Converts an approved Software Requirements Specification (SRS) into a structured
    Work Breakdown Structure (WBS), project timeline, milestone schedule, and risk management plan.
    """

    def __init__(self, llm_service: Optional[LLMService] = None):
        self.llm = llm_service or LLMService()

    def generate_plan(
        self,
        srs: RequirementDocument,
        budget: Optional[str] = None,
        preferred_timeline: Optional[str] = None,
        team_size: Optional[str] = None,
        available_resources: Optional[str] = None,
        technical_constraints: Optional[Dict[str, Any]] = None,
        progress_callback: Optional[Callable[[int], None]] = None,
    ) -> PlanningDocument:
        """
        Generates the structured planning document based on the approved SRS and planning parameters.
        """
        system_prompt = """You are a Technical Project Lead (PMP).
Convert the SRS into a concise, realistic Project Plan JSON.

TARGET STRUCTURE & CONCISENESS:
- Include 5-7 WBS tasks (TASK-001..), each linking to requirement IDs in `related_requirement_ids`.
- Include 3-4 Milestones (M-1..), 2-3 Resource roles, 3-4 Risks (R-1..), Deliverables, and Estimation Assumptions.
- Keep descriptions to 1 sentence each.
- JSON item formats:
  tasks: [{"id":"TASK-001","name":"...","description":"...","related_requirement_ids":["FR-001"],"estimated_duration":"3 days","dependencies":[],"suggested_responsibility":"Backend Dev","priority":"High|Medium|Low"}]
  milestones: [{"id":"M-1","title":"...","target_timeline":"Week 2","deliverables":["..."]}]
  resource_allocation: [{"role":"Backend Engineer","count":1,"skills":["Python","FastAPI"]}]
  risk_matrix: [{"id":"R-1","risk":"...","severity":"High|Medium|Low","probability":"Medium","mitigation_strategy":"..."}]
  project_deliverables: ["Working MVP","SRS & Design Docs"]
  estimation_assumptions: ["..."]
- Return ONLY valid JSON."""

        fr_list = [
            {"id": req.id, "title": req.title, "priority": req.priority}
            for req in srs.functional_requirements
        ]
        nfr_list = [
            {"id": req.id, "title": req.title}
            for req in srs.non_functional_requirements
        ]

        user_prompt = (
            f"OVERVIEW: {srs.project_overview[:400]}\n"
            f"FRs: {json.dumps(fr_list, separators=(',', ':'))}\n"
            f"NFRs: {json.dumps(nfr_list, separators=(',', ':'))}\n"
            f"CONSTRAINTS: Budget={budget or 'Standard MVP'}, Timeline={preferred_timeline or '6 weeks'}, "
            f"Team={team_size or '3 engineers'}, Tech={json.dumps(technical_constraints or {}, separators=(',', ':'))}\n"
            f"Generate the PlanningDocument JSON."
        )

        return self.llm.generate_structured(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            schema_class=PlanningDocument,
            temperature=0.2,
            max_tokens=950,
            progress_callback=progress_callback,
        )
