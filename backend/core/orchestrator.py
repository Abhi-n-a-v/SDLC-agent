import logging
import time
from typing import Any, Callable, Dict, Optional

from backend.agents.design_agent import DesignAgent
from backend.agents.manager_agent import ManagerAgent
from backend.agents.planning_agent import PlanningAgent
from backend.agents.requirement_agent import RequirementAgent
from backend.core.llm_service import LLMService
from backend.core.prompt_validation import require_valid_software_project_idea
from backend.database.models import (
    ClarificationRepository,
    DocumentRepository,
    ExecutionRepository,
    ProjectRepository,
)
from backend.schemas.clarification_schema import PromptAnalysis
from backend.schemas.design_schema import DesignDocument
from backend.schemas.manager_schema import ManagerValidationReport
from backend.schemas.planning_schema import PlanningDocument
from backend.schemas.requirement_schema import RequirementDocument
from backend.schemas.usecase_schema import UseCaseDocument
from backend.services.formatter import MarkdownFormatter

logger = logging.getLogger("sdlc_agent.orchestrator")

ProgressCallback = Callable[[str, str, int, str], None]
# Callback signature: (agent_name, status, progress_percent, current_step)


class MultiAgentOrchestrator:
    """
    Coordinates the four specialized SDLC agents, persists outputs into SQLite,
    and streams live status updates to clients.
    """

    def __init__(self, llm_service: Optional[LLMService] = None):
        self.llm = llm_service or LLMService()
        self.req_agent = RequirementAgent(self.llm)
        self.plan_agent = PlanningAgent(self.llm)
        self.design_agent = DesignAgent(self.llm)
        self.manager_agent = ManagerAgent(self.llm)

    def analyze_prompt(
        self,
        project_id: str,
        idea: str,
        constraints: Optional[Dict[str, Any]] = None,
        callback: Optional[ProgressCallback] = None,
    ) -> PromptAnalysis:
        """
        Step 1: Runs upfront analysis before full workflow execution.
        Identifies domain, clarification questions, and proactive AI suggestions.
        """
        require_valid_software_project_idea(idea)

        if callback:
            callback("Requirement Agent", "running", 25, "Analyzing project idea for clarifications")
        ExecutionRepository.record(project_id, "Requirement Agent", "running", 25, "Analyzing prompt")

        try:
            analysis = self.req_agent.analyze_for_clarification(idea, constraints)
            ClarificationRepository.save(project_id, analysis.model_dump())
            ProjectRepository.update_status(project_id, "clarified")

            if callback:
                callback("Requirement Agent", "completed", 100, "Clarifications identified")
            ExecutionRepository.record(project_id, "Requirement Agent", "completed", 100, "Clarifications ready")
            return analysis

        except Exception as e:
            logger.error(f"Prompt analysis failed for project {project_id}: {str(e)}", exc_info=True)
            ProjectRepository.update_status(project_id, "failed")
            if callback:
                callback("Requirement Agent", "failed", 0, f"Analysis error: {str(e)}")
            ExecutionRepository.record(project_id, "Requirement Agent", "failed", 0, "Failed", str(e))
            raise

    @staticmethod
    def _make_token_cb(
        callback: Optional[ProgressCallback],
        agent_name: str,
        base_pct: int,
        max_pct: int,
        expected_tokens: int,
        label: str,
    ) -> Optional[Callable[[int], None]]:
        if not callback:
            return None

        def _on_tokens(tokens: int):
            pct = min(max_pct, base_pct + int(((max_pct - base_pct) * tokens) / max(expected_tokens, 1)))
            callback(agent_name, "running", pct, f"{label} ({tokens} tokens generated)")

        return _on_tokens

    def run_full_workflow(
        self,
        project_id: str,
        clarifications: Optional[Dict[str, str]] = None,
        callback: Optional[ProgressCallback] = None,
    ) -> Dict[str, Any]:
        """
        Executes the end-to-end multi-agent workflow:
        Requirement Agent -> Planning Agent -> Design Agent -> Manager Agent
        """
        project = ProjectRepository.get_by_id(project_id)
        if not project:
            raise ValueError(f"Project with ID {project_id} not found.")

        require_valid_software_project_idea(project["idea"])
        self.llm.require_available_model()
        ProjectRepository.update_status(project_id, "running")
        idea = project["idea"]
        constraints = project.get("constraints") or {}
        preferred_stack = project.get("preferred_stack") or ""
        budget = project.get("budget") or ""
        timeline = project.get("timeline") or ""
        team_size = project.get("team_size") or ""

        if not clarifications:
            clarif_data = ClarificationRepository.get(project_id)
            if clarif_data:
                clarifications = clarif_data.get("user_answers") or {}

        # Extract preferred stack from clarifications if user answered stack question there
        if not preferred_stack and clarifications:
            for qid, ans in clarifications.items():
                if any(k in str(ans).lower() for k in ("react", "next", "django", "fastapi", "vue", "node", "python")):
                    preferred_stack = str(ans)
                    break

        t_workflow = time.time()
        try:
            # ----------------------------------------------------
            # STAGE 1: Requirement Agent (Generates SRS)
            # ----------------------------------------------------
            t_stage = time.time()
            logger.info(f"[{project_id}] Starting Requirement Agent...")
            if callback:
                callback("Requirement Agent", "running", 15, "Synthesizing requirements and generating SRS...")
            ExecutionRepository.record(project_id, "Requirement Agent", "running", 15, "Generating SRS")

            srs: RequirementDocument = self.req_agent.generate_srs(
                project_idea=idea,
                constraints=constraints,
                clarifications=clarifications,
                progress_callback=self._make_token_cb(
                    callback, "Requirement Agent", 20, 60, 1000, "Generating SRS"
                ),
            )
            srs_md = MarkdownFormatter.format_srs(srs)
            DocumentRepository.save(project_id, "srs", srs.model_dump(), srs_md)

            if callback:
                callback("Requirement Agent", "running", 65, "Generating Use Cases & UML Diagrams...")
            ExecutionRepository.record(project_id, "Requirement Agent", "running", 65, "Generating Use Cases")

            use_cases: UseCaseDocument = self.req_agent.generate_use_cases(
                srs=srs,
                progress_callback=self._make_token_cb(
                    callback, "Requirement Agent", 70, 95, 850, "Creating Use Cases & Diagrams"
                ),
            )
            uc_md = MarkdownFormatter.format_use_cases(use_cases)
            DocumentRepository.save(project_id, "use_cases", use_cases.model_dump(), uc_md)

            dur_srs = round(time.time() - t_stage, 1)
            if callback:
                callback("Requirement Agent", "completed", 100, f"SRS & Use Cases generated in {dur_srs}s")
            ExecutionRepository.record(project_id, "Requirement Agent", "completed", 100, f"SRS & Use Cases Completed ({dur_srs}s)")

            # ----------------------------------------------------
            # STAGE 2: Planning Agent (Generates Project Plan)
            # ----------------------------------------------------
            t_stage = time.time()
            logger.info(f"[{project_id}] Starting Planning Agent...")
            if callback:
                callback("Planning Agent", "running", 15, "Creating WBS, schedule, and risk matrix...")
            ExecutionRepository.record(project_id, "Planning Agent", "running", 15, "Creating Plan")

            plan: PlanningDocument = self.plan_agent.generate_plan(
                srs=srs,
                budget=budget,
                preferred_timeline=timeline,
                team_size=team_size,
                technical_constraints=constraints,
                progress_callback=self._make_token_cb(
                    callback, "Planning Agent", 20, 95, 700, "Building WBS & timeline"
                ),
            )
            plan_md = MarkdownFormatter.format_plan(plan)
            DocumentRepository.save(project_id, "plan", plan.model_dump(), plan_md)

            dur_plan = round(time.time() - t_stage, 1)
            if callback:
                callback("Planning Agent", "completed", 100, f"Project plan created in {dur_plan}s")
            ExecutionRepository.record(project_id, "Planning Agent", "completed", 100, f"Plan Completed ({dur_plan}s)")

            # ----------------------------------------------------
            # STAGE 3: Design Agent (Generates HLD, LLD, DB, Mermaid)
            # ----------------------------------------------------
            t_stage = time.time()
            logger.info(f"[{project_id}] Starting Design Agent...")
            if callback:
                callback("Design Agent", "running", 15, "Generating architecture diagrams and technical design...")
            ExecutionRepository.record(project_id, "Design Agent", "running", 15, "Designing System")

            design: DesignDocument = self.design_agent.generate_design(
                srs=srs,
                plan=plan,
                preferred_stack=preferred_stack,
                technical_constraints=constraints,
                progress_callback=self._make_token_cb(
                    callback, "Design Agent", 20, 95, 950, "Designing architecture & DB"
                ),
            )
            design_md = MarkdownFormatter.format_design(design)
            DocumentRepository.save(project_id, "design", design.model_dump(), design_md)

            dur_design = round(time.time() - t_stage, 1)
            if callback:
                callback("Design Agent", "completed", 100, f"Technical design generated in {dur_design}s")
            ExecutionRepository.record(project_id, "Design Agent", "completed", 100, f"Design Completed ({dur_design}s)")

            # ----------------------------------------------------
            # STAGE 4: Manager Agent (Consistency & Quality Audit)
            # ----------------------------------------------------
            t_stage = time.time()
            logger.info(f"[{project_id}] Starting Manager Agent...")
            if callback:
                callback("Manager Agent", "running", 20, "Performing cross-artifact consistency review...")
            ExecutionRepository.record(project_id, "Manager Agent", "running", 20, "Validating Outputs")

            report: ManagerValidationReport = self.manager_agent.validate_workflow_outputs(
                srs=srs,
                plan=plan,
                design=design,
                progress_callback=self._make_token_cb(
                    callback, "Manager Agent", 30, 95, 450, "Auditing consistency"
                ),
            )
            report_md = MarkdownFormatter.format_manager_report(report)
            DocumentRepository.save(project_id, "manager_report", report.model_dump(), report_md)

            dur_mgr = round(time.time() - t_stage, 1)
            total_dur = round(time.time() - t_workflow, 1)
            logger.info(f"[{project_id}] Full workflow completed in {total_dur}s")
            if callback:
                callback("Manager Agent", "completed", 100, f"Audit complete in {dur_mgr}s (Total: {total_dur}s)")
            ExecutionRepository.record(project_id, "Manager Agent", "completed", 100, f"Score: {report.validation_score} ({dur_mgr}s)")

            ProjectRepository.update_status(project_id, "completed")
            return {
                "project_id": project_id,
                "status": "completed",
                "elapsed_seconds": total_dur,
                "srs": srs.model_dump(),
                "use_cases": use_cases.model_dump(),
                "plan": plan.model_dump(),
                "design": design.model_dump(),
                "manager_report": report.model_dump(),
            }

        except Exception as e:
            logger.error(f"Workflow execution failed for project {project_id}: {str(e)}", exc_info=True)
            ProjectRepository.update_status(project_id, "failed")
            if callback:
                callback("Manager Agent", "failed", 0, f"Workflow failed: {str(e)}")
            ExecutionRepository.record(project_id, "Manager Agent", "failed", 0, "Execution failed", str(e))
            raise

    def run_single_agent(
        self,
        project_id: str,
        agent_name: str,
        callback: Optional[ProgressCallback] = None,
    ) -> Dict[str, Any]:
        """
        Runs an individual agent if its prerequisite inputs are available.
        """
        project = ProjectRepository.get_by_id(project_id)
        if not project:
            raise ValueError(f"Project with ID {project_id} not found.")

        require_valid_software_project_idea(project["idea"])
        self.llm.require_available_model()
        agent_key = agent_name.lower()
        all_docs = DocumentRepository.get_all_for_project(project_id)

        if "requirement" in agent_key:
            if callback:
                callback("Requirement Agent", "running", 20, "Regenerating SRS...")
            srs = self.req_agent.generate_srs(
                project_idea=project["idea"],
                constraints=project.get("constraints") or {},
            )
            srs_md = MarkdownFormatter.format_srs(srs)
            DocumentRepository.save(project_id, "srs", srs.model_dump(), srs_md)
            if callback:
                callback("Requirement Agent", "completed", 100, "SRS regenerated")
            return {"srs": srs.model_dump()}

        elif "planning" in agent_key:
            if "srs" not in all_docs:
                raise ValueError("Requirement SRS must be generated before running Planning Agent.")
            srs = RequirementDocument.model_validate(all_docs["srs"]["content"])
            if callback:
                callback("Planning Agent", "running", 30, "Regenerating Project Plan...")
            plan = self.plan_agent.generate_plan(
                srs=srs,
                budget=project.get("budget"),
                preferred_timeline=project.get("timeline"),
                team_size=project.get("team_size"),
            )
            plan_md = MarkdownFormatter.format_plan(plan)
            DocumentRepository.save(project_id, "plan", plan.model_dump(), plan_md)
            if callback:
                callback("Planning Agent", "completed", 100, "Plan regenerated")
            return {"plan": plan.model_dump()}

        elif "design" in agent_key:
            if "srs" not in all_docs:
                raise ValueError("Requirement SRS must be generated before running Design Agent.")
            srs = RequirementDocument.model_validate(all_docs["srs"]["content"])
            plan = (
                PlanningDocument.model_validate(all_docs["plan"]["content"])
                if "plan" in all_docs
                else None
            )
            if callback:
                callback("Design Agent", "running", 30, "Regenerating Architecture & Design...")
            design = self.design_agent.generate_design(
                srs=srs,
                plan=plan,
                preferred_stack=project.get("preferred_stack"),
            )
            design_md = MarkdownFormatter.format_design(design)
            DocumentRepository.save(project_id, "design", design.model_dump(), design_md)
            if callback:
                callback("Design Agent", "completed", 100, "Design regenerated")
            return {"design": design.model_dump()}

        elif "manager" in agent_key:
            if not ("srs" in all_docs and "plan" in all_docs and "design" in all_docs):
                raise ValueError("SRS, Plan, and Design must all exist to run Manager Agent.")
            srs = RequirementDocument.model_validate(all_docs["srs"]["content"])
            plan = PlanningDocument.model_validate(all_docs["plan"]["content"])
            design = DesignDocument.model_validate(all_docs["design"]["content"])
            if callback:
                callback("Manager Agent", "running", 40, "Auditing consistency...")
            report = self.manager_agent.validate_workflow_outputs(srs, plan, design)
            report_md = MarkdownFormatter.format_manager_report(report)
            DocumentRepository.save(project_id, "manager_report", report.model_dump(), report_md)
            if callback:
                callback("Manager Agent", "completed", 100, "Validation complete")
            return {"manager_report": report.model_dump()}

        else:
            raise ValueError(f"Unknown agent: {agent_name}")
