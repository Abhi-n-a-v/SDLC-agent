from typing import Any, List, Literal
from pydantic import BaseModel, Field, model_validator
from backend.schemas.coerce import coerce_str_list, coerce_text


class Component(BaseModel):
    name: str = "Component"
    responsibility: str = "Handles core operations"
    technologies: List[str] = Field(default_factory=list)
    dependencies: List[str] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def normalize_component(cls, data: Any) -> Any:
        if isinstance(data, str):
            return {"name": data, "responsibility": data}
        if isinstance(data, dict):
            name = data.get("name") or data.get("title") or data.get("component") or "Component"
            resp = data.get("responsibility") or data.get("description") or "Core service"
            techs = coerce_str_list(data.get("technologies") or data.get("technology"))
            deps = coerce_str_list(data.get("dependencies"))
            return {
                "name": str(name),
                "responsibility": str(resp),
                "technologies": techs,
                "dependencies": deps,
            }
        return data


class DataFlowStep(BaseModel):
    step_number: int = 1
    from_component: str = "Client"
    to_component: str = "API"
    description: str = "Data request"

    @model_validator(mode="before")
    @classmethod
    def normalize_step(cls, data: Any) -> Any:
        if isinstance(data, str):
            return {"step_number": 1, "from_component": "Client", "to_component": "System", "description": data}
        if isinstance(data, dict):
            try:
                num = int(data.get("step_number") or data.get("step") or 1)
            except (TypeError, ValueError):
                num = 1
            return {
                "step_number": num,
                "from_component": str(data.get("from_component") or data.get("from") or data.get("source") or "Client"),
                "to_component": str(data.get("to_component") or data.get("to") or data.get("target") or "Backend"),
                "description": str(data.get("description") or data.get("action") or "Data transfer"),
            }
        return data


class ApiEndpoint(BaseModel):
    method: Literal["GET", "POST", "PUT", "DELETE", "PATCH"] = "GET"
    path: str = "/"
    summary: str = "Endpoint"
    request_payload: str = "{}"
    response_payload: str = "{}"
    status_codes: List[int] = Field(default_factory=lambda: [200, 400, 500])

    @model_validator(mode="before")
    @classmethod
    def normalize_endpoint(cls, data: Any) -> Any:
        if isinstance(data, str):
            return {"method": "GET", "path": data, "summary": data}
        if isinstance(data, dict):
            raw_m = str(data.get("method", "GET")).upper()
            method = raw_m if raw_m in ["GET", "POST", "PUT", "DELETE", "PATCH"] else "GET"
            path = data.get("path") or data.get("endpoint") or data.get("url") or "/"
            summary = data.get("summary") or data.get("description") or "API endpoint"
            req_p = data.get("request_payload") or data.get("request") or "{}"
            res_p = data.get("response_payload") or data.get("response") or "{}"
            return {
                "method": method,
                "path": str(path),
                "summary": str(summary),
                "request_payload": str(req_p),
                "response_payload": str(res_p),
                "status_codes": [200, 400, 500],
            }
        return data


class DatabaseColumn(BaseModel):
    name: str = "id"
    data_type: str = "INTEGER"
    is_primary_key: bool = False
    is_foreign_key: bool = False
    references: str = ""
    constraints: str = ""

    @model_validator(mode="before")
    @classmethod
    def normalize_col(cls, data: Any) -> Any:
        if isinstance(data, str):
            return {"name": data, "data_type": "TEXT"}
        if isinstance(data, dict):
            return {
                "name": str(data.get("name") or data.get("column") or "id"),
                "data_type": str(data.get("data_type") or data.get("type") or "TEXT"),
                "is_primary_key": bool(data.get("is_primary_key") or data.get("pk", False)),
                "is_foreign_key": bool(data.get("is_foreign_key") or data.get("fk", False)),
                "references": str(data.get("references") or ""),
                "constraints": str(data.get("constraints") or ""),
            }
        return data


class DatabaseEntity(BaseModel):
    table_name: str = "table"
    description: str = "Data entity"
    columns: List[DatabaseColumn] = Field(default_factory=list)
    relationships: List[str] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def normalize_entity(cls, data: Any) -> Any:
        if isinstance(data, str):
            return {"table_name": data, "description": data}
        if isinstance(data, dict):
            tname = data.get("table_name") or data.get("name") or data.get("entity") or "entity"
            desc = data.get("description") or f"Stores {tname} records"
            cols = data.get("columns") or data.get("attributes") or []
            if isinstance(cols, dict):
                cols = [{"name": k, "data_type": str(v)} for k, v in cols.items()]
            rels = coerce_str_list(data.get("relationships"))
            return {
                "table_name": str(tname),
                "description": str(desc),
                "columns": cols,
                "relationships": rels,
            }
        return data


class TechStackRecommendation(BaseModel):
    category: str = "Backend"
    technology: str = "FastAPI"
    justification: str = "High performance"

    @model_validator(mode="before")
    @classmethod
    def normalize_tech(cls, data: Any) -> Any:
        if isinstance(data, str):
            return {"category": "Technology", "technology": data, "justification": "Project requirement fit"}
        if isinstance(data, dict):
            return {
                "category": str(data.get("category") or data.get("layer") or "Stack"),
                "technology": str(data.get("technology") or data.get("name") or data.get("tool") or "Standard"),
                "justification": str(data.get("justification") or data.get("reason") or "Fits project scale and stack"),
            }
        return data


class DesignDocument(BaseModel):
    hld_architecture_summary: str = ""
    major_components: List[Component] = Field(default_factory=list)
    component_communication: str = ""
    data_flows: List[DataFlowStep] = Field(default_factory=list)
    external_integrations: List[str] = Field(default_factory=list)
    lld_module_breakdown: List[Component] = Field(default_factory=list)
    api_endpoints: List[ApiEndpoint] = Field(default_factory=list)
    database_entities: List[DatabaseEntity] = Field(default_factory=list)
    database_relationships_summary: str = ""
    tech_stack: List[TechStackRecommendation] = Field(default_factory=list)
    mermaid_architecture_diagram: str = ""
    mermaid_er_diagram: str = ""
    design_recommendations: List[str] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def normalize_design(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data

        ts = data.get("tech_stack")
        if isinstance(ts, dict):
            data["tech_stack"] = [
                {"category": str(k), "technology": str(v), "justification": "Recommended for project requirements"}
                for k, v in ts.items()
            ]

        for str_list_field in ("external_integrations", "design_recommendations"):
            if str_list_field in data:
                data[str_list_field] = coerce_str_list(data[str_list_field])

        for str_field in (
            "hld_architecture_summary",
            "component_communication",
            "database_relationships_summary",
            "mermaid_architecture_diagram",
            "mermaid_er_diagram",
        ):
            if str_field in data:
                data[str_field] = coerce_text(data[str_field])

        return data
