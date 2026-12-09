from typing import Any, List
from pydantic import BaseModel, Field, model_validator
from backend.schemas.coerce import coerce_str_list, coerce_text


class UseCaseSpec(BaseModel):
    id: str = "UC-001"
    title: str = "Use Case"
    primary_actor: str = "User"
    related_requirements: List[str] = Field(default_factory=list)
    preconditions: List[str] = Field(default_factory=list)
    main_flow: List[str] = Field(default_factory=list)
    alternative_flows: List[str] = Field(default_factory=list)
    postconditions: List[str] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def normalize_uc(cls, data: Any) -> Any:
        if isinstance(data, str):
            return {"id": "UC-001", "title": data, "main_flow": [data]}
        if isinstance(data, dict):
            return {
                "id": str(data.get("id") or data.get("use_case_id") or "UC-001"),
                "title": str(data.get("title") or data.get("name") or "Use Case"),
                "primary_actor": str(data.get("primary_actor") or data.get("actor") or "User"),
                "related_requirements": coerce_str_list(data.get("related_requirements") or data.get("requirements")),
                "preconditions": coerce_str_list(data.get("preconditions")),
                "main_flow": coerce_str_list(data.get("main_flow") or data.get("steps") or data.get("flow")),
                "alternative_flows": coerce_str_list(data.get("alternative_flows") or data.get("exceptions")),
                "postconditions": coerce_str_list(data.get("postconditions")),
            }
        return data


class UseCaseDocument(BaseModel):
    overview: str = ""
    actors_summary: List[str] = Field(default_factory=list)
    use_cases: List[UseCaseSpec] = Field(default_factory=list)
    mermaid_use_case_diagram: str = ""
    mermaid_sequence_diagram: str = ""
    mermaid_activity_diagram: str = ""

    @model_validator(mode="before")
    @classmethod
    def normalize_uc_doc(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        for s in ("overview", "mermaid_use_case_diagram", "mermaid_sequence_diagram", "mermaid_activity_diagram"):
            if s in data:
                data[s] = coerce_text(data[s])
        if "actors_summary" in data:
            data["actors_summary"] = coerce_str_list(data["actors_summary"])
        return data
