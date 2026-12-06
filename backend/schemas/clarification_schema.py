from pydantic import BaseModel, Field
from typing import List, Literal, Optional

class ClarificationQuestion(BaseModel):
    id: str
    question: str
    category: str = "general"  # architecture, security, deployment, functional, timeline
    recommended_answer: str
    options: List[str] = Field(default_factory=list)
    user_answer: Optional[str] = None

class AISuggestion(BaseModel):
    id: str
    title: str
    description: str
    icon: Literal["trend", "shield", "layers", "speed", "lock"] = "layers"
    category: str = "Architecture"
    impact: str = "Medium"

class PromptAnalysis(BaseModel):
    project_summary: str
    domain: str
    clarification_questions: List[ClarificationQuestion] = Field(default_factory=list)
    suggestions: List[AISuggestion] = Field(default_factory=list)
    assumptions: List[str] = Field(default_factory=list)
    detected_constraints: List[str] = Field(default_factory=list)
