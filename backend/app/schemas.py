from __future__ import annotations

from pydantic import BaseModel, Field


class Employee(BaseModel):
    id: int
    name: str
    email: str
    position_name: str


class Leader(Employee):
    descendant_count: int


class Question(BaseModel):
    id: int
    text: str
    weight: int
    display_order: int


class EvaluationResponseInput(BaseModel):
    question_id: int
    score: int = Field(ge=1, le=4)


class EvaluationCreate(BaseModel):
    evaluator_id: int
    evaluatee_id: int
    cycle: str = Field(pattern=r"^\d{4}-W\d{2}$")
    responses: list[EvaluationResponseInput]


class ResponseDetail(BaseModel):
    question_id: int
    question: str
    weight: int
    score: int


class EvaluationDetail(BaseModel):
    id: int
    evaluator_id: int
    evaluator_name: str
    evaluatee_id: int
    evaluatee_name: str
    cycle: str
    weighted_score: float
    submitted_at: str
    responses: list[ResponseDetail]


class EvaluationSummary(BaseModel):
    id: int
    evaluator_id: int
    evaluator_name: str
    cycle: str
    weighted_score: float
    submitted_at: str


class TeamMember(Employee):
    depth: int
    relationship: str
    own_evaluation_id: int | None
    effective_evaluation_id: int | None
    effective_evaluator_name: str | None
    effective_weighted_score: float | None
    latest_evaluation_id: int | None
    latest_evaluator_name: str | None
    latest_weighted_score: float | None
    latest_cycle: str | None
    can_evaluate: bool


class TeamResponse(BaseModel):
    leader: Employee
    cycle: str
    total: int
    completed_by_leader: int
    members: list[TeamMember]


class HealthResponse(BaseModel):
    status: str
