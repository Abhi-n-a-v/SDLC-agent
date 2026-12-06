import asyncio
import logging
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, BackgroundTasks, HTTPException, Query, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from backend.api.websocket import ws_manager
from backend.core.llm_service import LLMService
from backend.core.orchestrator import MultiAgentOrchestrator
from backend.database.models import (
    ClarificationRepository,
    DocumentRepository,
    ExecutionRepository,
    ProjectRepository,
)
from backend.services.document_service import DocumentExportService

logger = logging.getLogger("sdlc_agent.routes")
router = APIRouter()
llm_service = LLMService()
orchestrator = MultiAgentOrchestrator(llm_service)


# ----------------------------------------------------
# Request & Response Schemas
# ----------------------------------------------------

class CreateProjectRequest(BaseModel):
    name: str = Field(..., min_length=1)
    idea: str = Field(..., min_length=3)
    description: Optional[str] = ""
    preferred_stack: Optional[str] = ""
    budget: Optional[str] = ""
    timeline: Optional[str] = ""
    team_size: Optional[str] = ""
    constraints: Optional[Dict[str, Any]] = None


class ExecuteWorkflowRequest(BaseModel):
    clarifications: Optional[Dict[str, str]] = None


class UpdateDocumentRequest(BaseModel):
    markdown_text: str
    content_json: Optional[Dict[str, Any]] = None


class UpdateSettingsRequest(BaseModel):
    model: str


@router.post("/settings/model")
def set_active_model(req: UpdateSettingsRequest):
    """Dynamically switches the active Ollama model across all agents."""
    llm_service.model = req.model
    orchestrator.req_agent.llm.model = req.model
    orchestrator.plan_agent.llm.model = req.model
    orchestrator.design_agent.llm.model = req.model
    orchestrator.manager_agent.llm.model = req.model
    return {"message": f"Active model switched to {req.model}", "model": req.model}


# ----------------------------------------------------
# Health Check
# ----------------------------------------------------

@router.get("/health")
def get_health():
    """Returns local Ollama health status and active configuration."""
    health = llm_service.check_health()
    return {
        "status": "healthy" if health.get("status") == "ok" else "degraded",
        "llm": health,
    }


# ----------------------------------------------------
# Project CRUD
# ----------------------------------------------------

@router.post("/projects", status_code=status.HTTP_201_CREATED)
def create_project(req: CreateProjectRequest):
    """Creates a new project specification."""
    project = ProjectRepository.create(
        name=req.name,
        idea=req.idea,
        description=req.description or "",
        preferred_stack=req.preferred_stack or "",
        budget=req.budget or "",
        timeline=req.timeline or "",
        team_size=req.team_size or "",
        constraints=req.constraints,
    )
    return project


@router.get("/projects")
def list_projects():
    """Lists all saved projects in reverse chronological order."""
    return ProjectRepository.list_all()


@router.get("/projects/{project_id}")
def get_project(project_id: str):
    """Fetches details for a single project."""
    project = ProjectRepository.get_by_id(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.delete("/projects/{project_id}")
def delete_project(project_id: str):
    """Deletes a project and all associated artifacts."""
    deleted = ProjectRepository.delete(project_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Project not found")
    return {"message": "Project deleted successfully", "id": project_id}


# ----------------------------------------------------
# Prompt Analysis & Clarification
# ----------------------------------------------------

@router.post("/projects/{project_id}/analyze")
async def analyze_project_prompt(project_id: str):
    """
    Step 1: Runs prompt analysis on the idea to identify domain,
    ambiguities, clarification questions, and proactive suggestions.
    """
    project = ProjectRepository.get_by_id(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    loop = asyncio.get_running_loop()

    def progress_cb(agent_name, agent_status, pct, step):
        msg = {
            "type": "agent_progress",
            "project_id": project_id,
            "agent_name": agent_name,
            "status": agent_status,
            "progress_percent": pct,
            "current_step": step,
        }
        asyncio.run_coroutine_threadsafe(ws_manager.broadcast_to_project(project_id, msg), loop)

    try:
        analysis = await asyncio.to_thread(
            orchestrator.analyze_prompt,
            project_id=project_id,
            idea=project["idea"],
            constraints=project.get("constraints"),
            callback=progress_cb,
        )
        return analysis.model_dump()
    except Exception as e:
        logger.error(f"Analysis failed: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@router.get("/projects/{project_id}/clarifications")
def get_project_clarifications(project_id: str):
    """Fetches saved clarification questions and analysis."""
    clarif = ClarificationRepository.get(project_id)
    if not clarif:
        raise HTTPException(status_code=404, detail="No clarifications found for this project.")
    return clarif


# ----------------------------------------------------
# Multi-Agent Workflow Execution
# ----------------------------------------------------

def _run_workflow_worker(project_id: str, clarifications: Optional[Dict[str, str]], loop: asyncio.AbstractEventLoop):
    def progress_cb(agent_name, agent_status, pct, step):
        msg = {
            "type": "agent_progress",
            "project_id": project_id,
            "agent_name": agent_name,
            "status": agent_status,
            "progress_percent": pct,
            "current_step": step,
        }
        asyncio.run_coroutine_threadsafe(ws_manager.broadcast_to_project(project_id, msg), loop)

    try:
        orchestrator.run_full_workflow(
            project_id=project_id,
            clarifications=clarifications,
            callback=progress_cb,
        )
        complete_msg = {
            "type": "workflow_completed",
            "project_id": project_id,
            "status": "completed",
        }
        asyncio.run_coroutine_threadsafe(ws_manager.broadcast_to_project(project_id, complete_msg), loop)
    except Exception as e:
        err_msg = {
            "type": "workflow_failed",
            "project_id": project_id,
            "error": str(e),
        }
        asyncio.run_coroutine_threadsafe(ws_manager.broadcast_to_project(project_id, err_msg), loop)


@router.post("/projects/{project_id}/execute")
async def execute_workflow(
    project_id: str,
    req: Optional[ExecuteWorkflowRequest] = None,
    background_tasks: BackgroundTasks = BackgroundTasks(),
):
    """
    Step 2: Executes the full multi-agent workflow in the background.
    Streams live status via WebSockets.
    """
    project = ProjectRepository.get_by_id(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    loop = asyncio.get_running_loop()
    clarifications = req.clarifications if req else None

    # Save answers if provided
    if clarifications:
        existing = ClarificationRepository.get(project_id)
        analysis_data = existing["analysis"] if existing else {}
        ClarificationRepository.save(project_id, analysis_data, clarifications)

    # Launch background execution
    background_tasks.add_task(_run_workflow_worker, project_id, clarifications, loop)

    return {
        "message": "Multi-agent workflow launched in background.",
        "project_id": project_id,
        "status": "running",
    }


@router.post("/projects/{project_id}/agent/{agent_name}")
async def execute_single_agent(project_id: str, agent_name: str):
    """Executes a single agent independently."""
    loop = asyncio.get_running_loop()

    def progress_cb(name, st, pct, step):
        msg = {
            "type": "agent_progress",
            "project_id": project_id,
            "agent_name": name,
            "status": st,
            "progress_percent": pct,
            "current_step": step,
        }
        asyncio.run_coroutine_threadsafe(ws_manager.broadcast_to_project(project_id, msg), loop)

    try:
        res = await asyncio.to_thread(
            orchestrator.run_single_agent,
            project_id=project_id,
            agent_name=agent_name,
            callback=progress_cb,
        )
        return res
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent execution failed: {str(e)}")


# ----------------------------------------------------
# Document Retrieval & Editing
# ----------------------------------------------------

@router.get("/projects/{project_id}/documents")
def get_documents(project_id: str):
    """Returns all generated documents for the project."""
    return DocumentRepository.get_all_for_project(project_id)


@router.get("/projects/{project_id}/documents/{doc_type}")
def get_single_document(project_id: str, doc_type: str):
    """Returns a specific document (srs, plan, design, manager_report)."""
    doc = DocumentRepository.get(project_id, doc_type)
    if not doc:
        raise HTTPException(status_code=404, detail=f"Document {doc_type} not found.")
    return doc


@router.put("/projects/{project_id}/documents/{doc_type}")
def update_document(project_id: str, doc_type: str, req: UpdateDocumentRequest):
    """Updates/edits an existing document's content and markdown text."""
    existing = DocumentRepository.get(project_id, doc_type)
    content = req.content_json if req.content_json is not None else (existing["content"] if existing else {})
    DocumentRepository.save(project_id, doc_type, content, req.markdown_text)
    return {"message": f"Document {doc_type} updated successfully."}


# ----------------------------------------------------
# Export Endpoints (PDF & DOCX)
# ----------------------------------------------------

@router.get("/projects/{project_id}/export/{doc_type}/{fmt}")
def export_single_document(project_id: str, doc_type: str, fmt: str):
    """Downloads an individual document as pdf or docx."""
    fmt = fmt.lower()
    if fmt not in ("pdf", "docx"):
        raise HTTPException(status_code=400, detail="Format must be 'pdf' or 'docx'")

    project = ProjectRepository.get_by_id(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    doc = DocumentRepository.get(project_id, doc_type)
    if not doc:
        raise HTTPException(status_code=404, detail=f"Document {doc_type} not found.")

    doc_titles = {
        "srs": "Software Requirements Specification (SRS)",
        "use_cases": "Use Case Specifications & UML Diagrams",
        "plan": "Project Execution Plan",
        "design": "Technical System Design",
        "manager_report": "Manager Validation Report",
    }
    title = doc_titles.get(doc_type, doc_type.upper())
    md_text = doc["markdown"]

    if fmt == "docx":
        file_path = DocumentExportService.export_docx(
            project_name=project["name"],
            doc_title=title,
            markdown_text=md_text,
        )
        return FileResponse(
            path=str(file_path),
            filename=file_path.name,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
    else:
        file_path = DocumentExportService.export_pdf(
            project_name=project["name"],
            doc_title=title,
            markdown_text=md_text,
        )
        return FileResponse(
            path=str(file_path),
            filename=file_path.name,
            media_type="application/pdf",
        )


@router.get("/projects/{project_id}/export-all/{fmt}")
def export_all_documents(project_id: str, fmt: str):
    """Downloads the complete combined engineering dossier as pdf or docx."""
    fmt = fmt.lower()
    if fmt not in ("pdf", "docx"):
        raise HTTPException(status_code=400, detail="Format must be 'pdf' or 'docx'")

    project = ProjectRepository.get_by_id(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    docs = DocumentRepository.get_all_for_project(project_id)
    if not docs:
        raise HTTPException(status_code=404, detail="No generated documents found for this project.")

    if fmt == "docx":
        file_path = DocumentExportService.export_all_docx(
            project_name=project["name"],
            documents=docs,
        )
        return FileResponse(
            path=str(file_path),
            filename=file_path.name,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
    else:
        file_path = DocumentExportService.export_all_pdf(
            project_name=project["name"],
            documents=docs,
        )
        return FileResponse(
            path=str(file_path),
            filename=file_path.name,
            media_type="application/pdf",
        )


# ----------------------------------------------------
# Executions History
# ----------------------------------------------------

@router.get("/projects/{project_id}/executions")
def get_execution_history(project_id: str):
    """Returns recent agent execution logs for the project."""
    return ExecutionRepository.get_latest(project_id)
