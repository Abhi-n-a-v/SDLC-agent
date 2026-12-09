import json
import logging
from typing import Any, Callable, Dict, Optional

from backend.core.llm_service import LLMService
from backend.schemas.design_schema import DesignDocument
from backend.schemas.planning_schema import PlanningDocument
from backend.schemas.requirement_schema import RequirementDocument
from backend.services.diagram_builder import ensure_design_diagrams

logger = logging.getLogger("sdlc_agent.agents.design")


class DesignAgent:
    """
    Translates the approved SRS and Project Plan into complete technical design specifications:
    High-Level Design (HLD), Low-Level Design (LLD), Database Schema, Tech Stack, and Mermaid diagrams.
    """

    def __init__(self, llm_service: Optional[LLMService] = None):
        self.llm = llm_service or LLMService()

    def generate_design(
        self,
        srs: RequirementDocument,
        plan: Optional[PlanningDocument] = None,
        preferred_stack: Optional[str] = None,
        technical_constraints: Optional[Dict[str, Any]] = None,
        progress_callback: Optional[Callable[[int], None]] = None,
    ) -> DesignDocument:
        """
        Generates comprehensive technical design documents adhering to the requirements.
        """
        system_prompt = """You are a Principal Software Architect.
Transform the SRS into a concise, production-grade Technical Design Document JSON.

TARGET STRUCTURE & CONCISENESS:
- Include 3-4 major_components, 3-4 data_flows, 3-4 lld_module_breakdown, 4-5 api_endpoints, 3-4 database_entities (with primary/foreign key columns), and 4 tech_stack recommendations.
- Generate valid, compact Mermaid syntax strings for `mermaid_architecture_diagram` (`graph TD; ...`) and `mermaid_er_diagram` (`erDiagram ...`).
- Keep descriptions concise (1 sentence each).
- JSON item formats:
  major_components / lld_module_breakdown: [{"name":"...","responsibility":"...","technologies":["..."],"dependencies":["..."]}]
  data_flows: [{"step_number":1,"from_component":"Client","to_component":"API","description":"..."}]
  api_endpoints: [{"method":"POST","path":"/api/...","summary":"...","request_payload":"{...}","response_payload":"{...}","status_codes":[200,400]}]
  database_entities: [{"table_name":"users","description":"...","columns":[{"name":"id","data_type":"UUID","is_primary_key":true,"is_foreign_key":false,"references":"","constraints":"NOT NULL"}],"relationships":["1:N with ..."]}]
  tech_stack: [{"category":"Frontend|Backend|Database|Infrastructure","technology":"...","justification":"..."}]
- Return ONLY valid JSON."""

        fr_summary = [
            {"id": req.id, "title": req.title, "desc": req.description[:120]}
            for req in srs.functional_requirements
        ]
        actors_summary = [a.name for a in srs.actors]
        plan_note = f"TIMELINE: {plan.project_timeline}" if plan else ""

        user_prompt = (
            f"OVERVIEW: {srs.project_overview[:350]}\n"
            f"ACTORS: {json.dumps(actors_summary, separators=(',', ':'))}\n"
            f"FRs: {json.dumps(fr_summary, separators=(',', ':'))}\n"
            f"NFRs: {[n.title for n in srs.non_functional_requirements]}\n"
            f"STACK: {preferred_stack or 'Modern standard web stack'} | {plan_note}\n"
            f"CONSTRAINTS: {json.dumps(technical_constraints or {}, separators=(',', ':'))}\n"
            f"Generate the DesignDocument JSON."
        )

        design = self.llm.generate_structured(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            schema_class=DesignDocument,
            temperature=0.2,
            max_tokens=1600,
            progress_callback=progress_callback,
        )
        return ensure_design_diagrams(design)
