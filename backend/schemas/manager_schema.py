import re
from typing import Any, List
from pydantic import BaseModel, Field, model_validator
from backend.schemas.coerce import coerce_str_list, coerce_text


class ValidationIssue(BaseModel):
    severity: str = "Info"  # Critical, Warning, Info
    category: str = "Consistency"
    message: str = "Standard check"
    affected_items: List[str] = Field(default_factory=list)
    recommended_action: str = "Review"

    @model_validator(mode="before")
    @classmethod
    def normalize_issue(cls, data: Any) -> Any:
        if isinstance(data, str):
            return {"severity": "Info", "category": "Consistency", "message": data}
        if isinstance(data, dict):
            return {
                "severity": str(data.get("severity") or "Warning"),
                "category": str(data.get("category") or "Consistency"),
                "message": str(data.get("message") or data.get("description") or data.get("issue") or "Consistency check"),
                "affected_items": coerce_str_list(data.get("affected_items")),
                "recommended_action": str(data.get("recommended_action") or data.get("action") or "Review item"),
            }
        return data


class RequirementCoverage(BaseModel):
    requirement_id: str = "FR-001"
    covered_in_planning: bool = True
    covered_in_design: bool = True
    details: str = "Covered"

    @model_validator(mode="before")
    @classmethod
    def normalize_cov(cls, data: Any) -> Any:
        if isinstance(data, str):
            return {"requirement_id": data, "details": data}
        if isinstance(data, dict):
            return {
                "requirement_id": str(data.get("requirement_id") or data.get("id") or "FR-001"),
                "covered_in_planning": bool(data.get("covered_in_planning", True)),
                "covered_in_design": bool(data.get("covered_in_design", True)),
                "details": str(data.get("details") or "Covered"),
            }
        return data


class ManagerValidationReport(BaseModel):
    overall_status: str = "Approved"
    validation_score: int = 90
    summary: str = "Audit completed successfully."
    coverage_analysis: List[RequirementCoverage] = Field(default_factory=list)
    identified_issues: List[ValidationIssue] = Field(default_factory=list)
    consistency_checks: List[str] = Field(default_factory=list)
    contradictions_detected: List[str] = Field(default_factory=list)
    recommendations_for_improvement: List[str] = Field(default_factory=list)
    human_approval_required: bool = False
    approval_notes: str = "All artifacts align with user specifications."

    @model_validator(mode="before")
    @classmethod
    def normalize_report(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data

        raw_score = data.get("validation_score", 90)
        if isinstance(raw_score, str):
            m = re.search(r"\d+", raw_score)
            raw_score = int(m.group()) if m else 90
        elif isinstance(raw_score, float):
            raw_score = int(raw_score)
        if isinstance(raw_score, int):
            data["validation_score"] = max(0, min(100, raw_score))

        cov = data.get("coverage_analysis")
        if isinstance(cov, dict):
            data["coverage_analysis"] = [
                {
                    "requirement_id": str(k),
                    "covered_in_planning": True,
                    "covered_in_design": True,
                    "details": str(v),
                }
                for k, v in cov.items()
            ]
        elif isinstance(cov, str):
            data["coverage_analysis"] = []

        for field in ("consistency_checks", "contradictions_detected", "recommendations_for_improvement"):
            if field in data:
                data[field] = coerce_str_list(data[field])

        for str_field in ("overall_status", "summary", "approval_notes"):
            if str_field in data:
                data[str_field] = coerce_text(data[str_field])

        return data
