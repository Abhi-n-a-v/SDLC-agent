import re
from typing import Any, List, Literal
from pydantic import BaseModel, Field, model_validator
from backend.schemas.coerce import coerce_str_list, coerce_text


class Actor(BaseModel):
    name: str = "User"
    description: str = "System Actor"

    @model_validator(mode="before")
    @classmethod
    def normalize_actor(cls, data: Any) -> Any:
        if isinstance(data, dict):
            name = data.get("name") or data.get("title") or data.get("role") or data.get("id") or "Actor"
            desc = data.get("description") or data.get("responsibility") or data.get("role") or str(name)
            return {"name": str(name), "description": str(desc)}
        if isinstance(data, str):
            return {"name": data, "description": data}
        return data


class Stakeholder(BaseModel):
    name: str = "Stakeholder"
    role: str = "Project Sponsor"
    interest: str = "Successful delivery"

    @model_validator(mode="before")
    @classmethod
    def normalize_stakeholder(cls, data: Any) -> Any:
        if isinstance(data, dict):
            name = data.get("name") or data.get("title") or data.get("role") or data.get("id") or "Stakeholder"
            role = data.get("role") or data.get("title") or "Owner"
            interest = data.get("interest") or data.get("description") or "Project Success"
            return {"name": str(name), "role": str(role), "interest": str(interest)}
        if isinstance(data, str):
            return {"name": data, "role": "Stakeholder", "interest": "Project Success"}
        return data


class Requirement(BaseModel):
    id: str = "FR-001"
    title: str = "Requirement"
    description: str = ""
    priority: Literal["Must", "Should", "Could"] = "Must"
    acceptance_criteria: List[str] = Field(default_factory=list)
    source: str = "user_input"
    confirmation_required: bool = False

    @model_validator(mode="before")
    @classmethod
    def normalize_req(cls, data: Any) -> Any:
        if isinstance(data, str):
            parts = data.split(":", 1)
            title = parts[0].strip()
            desc = parts[1].strip() if len(parts) > 1 else title
            return {
                "id": "FR-001",
                "title": title[:80],
                "description": desc,
                "priority": "Must",
                "acceptance_criteria": [desc],
                "source": "user_input",
                "confirmation_required": False,
            }
        if isinstance(data, dict):
            req_id = data.get("id")
            if not req_id:
                for k in data.keys():
                    if re.match(r"^(FR|NFR)-?\d+", str(k), re.IGNORECASE):
                        req_id = str(k)
                        break
            if not req_id:
                req_id = "FR-001"

            title = data.get("title") or data.get("name") or data.get(req_id) or str(req_id)
            desc = data.get("description") or str(title)

            raw_p = str(data.get("priority", "Must")).lower()
            if "must" in raw_p or "high" in raw_p:
                priority = "Must"
            elif "should" in raw_p or "med" in raw_p:
                priority = "Should"
            elif "could" in raw_p or "low" in raw_p:
                priority = "Could"
            else:
                priority = "Must"

            raw_src = str(data.get("source", "user_input")).lower()
            if "assump" in raw_src:
                source = "assumption"
            elif "recom" in raw_src:
                source = "recommendation"
            else:
                source = "user_input"

            ac = coerce_str_list(data.get("acceptance_criteria"))

            return {
                "id": str(req_id),
                "title": str(title),
                "description": str(desc),
                "priority": priority,
                "acceptance_criteria": ac,
                "source": source,
                "confirmation_required": bool(data.get("confirmation_required", False)),
            }
        return data


class BusinessRule(BaseModel):
    id: str = "BR-001"
    rule: str = ""

    @model_validator(mode="before")
    @classmethod
    def normalize_rule(cls, data: Any) -> Any:
        if isinstance(data, dict):
            rule_id = data.get("id")
            if not rule_id:
                for k in data.keys():
                    if re.match(r"^BR-?\d+", str(k), re.IGNORECASE):
                        rule_id = str(k)
                        break
            rule_id = rule_id or "BR-001"
            rule_text = (
                data.get("rule")
                or data.get("business_rule")
                or data.get("description")
                or data.get("title")
                or (data.get(rule_id) if rule_id in data else "")
                or coerce_text(data)
            )
            return {"id": str(rule_id), "rule": str(rule_text)}
        if isinstance(data, str):
            return {"id": "BR-001", "rule": data}
        return data


class RequirementDocument(BaseModel):
    project_overview: str = ""
    problem_statement: str = ""
    project_objectives: List[str] = Field(default_factory=list)
    project_scope: str = ""
    stakeholders: List[Stakeholder] = Field(default_factory=list)
    actors: List[Actor] = Field(default_factory=list)
    functional_requirements: List[Requirement] = Field(default_factory=list)
    non_functional_requirements: List[Requirement] = Field(default_factory=list)
    business_rules: List[BusinessRule] = Field(default_factory=list)
    assumptions: List[str] = Field(default_factory=list)
    constraints: List[str] = Field(default_factory=list)
    dependencies: List[str] = Field(default_factory=list)
    open_questions: List[str] = Field(default_factory=list)
    acceptance_criteria: List[str] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def normalize_doc(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        for field in (
            "project_objectives",
            "assumptions",
            "constraints",
            "dependencies",
            "open_questions",
            "acceptance_criteria",
        ):
            if field in data:
                data[field] = coerce_str_list(data[field])
        for str_field in ("project_overview", "problem_statement", "project_scope"):
            if str_field in data:
                data[str_field] = coerce_text(data[str_field])
        return data
