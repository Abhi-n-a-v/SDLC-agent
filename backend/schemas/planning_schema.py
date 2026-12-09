from typing import Any, List, Literal
from pydantic import BaseModel, Field, model_validator
from backend.schemas.coerce import coerce_str_list, coerce_text


class Task(BaseModel):
    id: str = "TASK-001"
    name: str = "Task"
    description: str = ""
    related_requirement_ids: List[str] = Field(default_factory=list)
    estimated_duration: str = "3 days"
    dependencies: List[str] = Field(default_factory=list)
    suggested_responsibility: str = "Engineering Team"
    priority: Literal["High", "Medium", "Low"] = "Medium"

    @model_validator(mode="before")
    @classmethod
    def normalize_task(cls, data: Any) -> Any:
        if isinstance(data, str):
            return {"id": "TASK-001", "name": data, "description": data}
        if isinstance(data, dict):
            task_id = data.get("id") or data.get("task_id") or "TASK-001"
            name = data.get("name") or data.get("title") or data.get("description") or str(task_id)
            desc = data.get("description") or str(name)
            reqs = coerce_str_list(data.get("related_requirement_ids") or data.get("requirements"))
            deps = coerce_str_list(data.get("dependencies"))
            dur = data.get("estimated_duration") or data.get("duration") or (
                f"{data['estimated_hours']} hours" if "estimated_hours" in data else "3 days"
            )
            resp = data.get("suggested_responsibility") or data.get("role") or data.get("owner") or "Developer"

            raw_p = str(data.get("priority", "Medium")).lower()
            if "high" in raw_p or "must" in raw_p:
                priority = "High"
            elif "low" in raw_p or "could" in raw_p:
                priority = "Low"
            else:
                priority = "Medium"

            return {
                "id": str(task_id),
                "name": str(name)[:100],
                "description": str(desc),
                "related_requirement_ids": reqs,
                "estimated_duration": str(dur),
                "dependencies": deps,
                "suggested_responsibility": str(resp),
                "priority": priority,
            }
        return data


class Milestone(BaseModel):
    id: str = "M-1"
    title: str = "Milestone"
    target_timeline: str = "Week 2"
    deliverables: List[str] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def normalize_milestone(cls, data: Any) -> Any:
        if isinstance(data, str):
            return {"id": "M-1", "title": data, "target_timeline": "TBD", "deliverables": [data]}
        if isinstance(data, dict):
            m_id = data.get("id") or "M-1"
            title = data.get("title") or data.get("name") or data.get("description") or "Milestone"
            timeline = data.get("target_timeline") or data.get("timeline") or data.get("date") or "Sprint 1"
            deliv = coerce_str_list(data.get("deliverables"))
            return {
                "id": str(m_id),
                "title": str(title),
                "target_timeline": str(timeline),
                "deliverables": deliv,
            }
        return data


class RiskItem(BaseModel):
    id: str = "R-1"
    risk: str = "Risk factor"
    severity: Literal["High", "Medium", "Low"] = "Medium"
    probability: Literal["High", "Medium", "Low"] = "Medium"
    mitigation_strategy: str = "Monitor and test"

    @model_validator(mode="before")
    @classmethod
    def normalize_risk(cls, data: Any) -> Any:
        if isinstance(data, str):
            return {"id": "R-1", "risk": data}
        if isinstance(data, dict):
            r_id = data.get("id") or "R-1"
            risk = data.get("risk") or data.get("description") or data.get("title") or "Identified risk"
            mit = data.get("mitigation_strategy") or data.get("mitigation") or "Standard QA and backups"

            raw_sev = str(data.get("severity") or data.get("impact") or "Medium").lower()
            sev = "High" if "high" in raw_sev else "Low" if "low" in raw_sev else "Medium"
            raw_prob = str(data.get("probability") or data.get("likelihood") or "Medium").lower()
            prob = "High" if "high" in raw_prob else "Low" if "low" in raw_prob else "Medium"

            return {
                "id": str(r_id),
                "risk": str(risk),
                "severity": sev,
                "probability": prob,
                "mitigation_strategy": str(mit),
            }
        return data


class ResourceRequirement(BaseModel):
    role: str = "Software Engineer"
    count: int = 1
    skills: List[str] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def normalize_resource(cls, data: Any) -> Any:
        if isinstance(data, str):
            return {"role": data, "count": 1, "skills": []}
        if isinstance(data, dict):
            role = data.get("role") or data.get("title") or data.get("name") or "Software Engineer"
            raw_count = data.get("count", 1)
            try:
                count = int(raw_count)
            except (TypeError, ValueError):
                count = 1
            skills = coerce_str_list(data.get("skills"))
            return {"role": str(role), "count": count, "skills": skills}
        return data


class PlanningDocument(BaseModel):
    project_summary: str = ""
    wbs_summary: str = ""
    tasks: List[Task] = Field(default_factory=list)
    milestones: List[Milestone] = Field(default_factory=list)
    project_timeline: str = ""
    resource_allocation: List[ResourceRequirement] = Field(default_factory=list)
    risk_matrix: List[RiskItem] = Field(default_factory=list)
    project_deliverables: List[str] = Field(default_factory=list)
    estimation_assumptions: List[str] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def normalize_plan(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data

        ra = data.get("resource_allocation")
        if isinstance(ra, str):
            data["resource_allocation"] = [{"role": ra, "count": 1, "skills": []}]
        elif isinstance(ra, dict):
            data["resource_allocation"] = [
                {"role": str(k), "count": v if isinstance(v, int) else 1, "skills": []}
                for k, v in ra.items()
            ]

        rm = data.get("risk_matrix")
        if isinstance(rm, dict):
            items = []
            for idx, (k, v) in enumerate(rm.items(), 1):
                if isinstance(v, dict):
                    items.append({
                        "id": f"R-{idx}",
                        "risk": v.get("risk") or str(k),
                        "severity": v.get("severity") or v.get("impact") or "Medium",
                        "probability": v.get("probability") or v.get("likelihood") or "Medium",
                        "mitigation_strategy": v.get("mitigation_strategy") or v.get("mitigation") or "Standard mitigation",
                    })
                else:
                    items.append({"id": f"R-{idx}", "risk": f"{k}: {v}"})
            data["risk_matrix"] = items

        if "project_deliverables" in data:
            data["project_deliverables"] = coerce_str_list(data["project_deliverables"])
        if "estimation_assumptions" in data:
            data["estimation_assumptions"] = coerce_str_list(data["estimation_assumptions"])
        for str_field in ("project_summary", "wbs_summary", "project_timeline"):
            if str_field in data:
                data[str_field] = coerce_text(data[str_field])
        return data
