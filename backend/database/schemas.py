"""
Pydantic schemas for API request/response validation.
"""
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID
from database.models import StudentLevel, TaskDomain, TaskStatus


# ── Auth Schemas ──────────────────────────────────────────

class StudentRegister(BaseModel):
    username: str = Field(..., min_length=3, max_length=100)
    email: str
    password: str = Field(..., min_length=8)
    full_name: Optional[str] = None


class StudentLogin(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    student_id: str


# ── Student Schemas ───────────────────────────────────────

class StudentProfile(BaseModel):
    id: UUID
    username: str
    email: str
    full_name: Optional[str]
    current_level: StudentLevel
    level_score: float
    reasoning_depth_avg: float
    total_tasks_completed: int
    total_study_time_minutes: float
    cognitive_profile: Dict[str, float]
    difficulty_comfort_zone: float
    learning_velocity: float
    diagnostic_completed: bool
    created_at: datetime
    last_active: datetime

    class Config:
        from_attributes = True


class CognitiveProfile(BaseModel):
    spatial: float = Field(0.5, ge=0, le=1)
    logical: float = Field(0.5, ge=0, le=1)
    verbal: float = Field(0.5, ge=0, le=1)
    abstract: float = Field(0.5, ge=0, le=1)
    analytical: float = Field(0.5, ge=0, le=1)
    creative: float = Field(0.5, ge=0, le=1)


# ── Task Schemas ──────────────────────────────────────────

class TaskResponse(BaseModel):
    id: UUID
    domain: TaskDomain
    difficulty: float
    title: str
    problem_statement: str
    constraints: List[str]
    hints: List[str]
    reasoning_steps_expected: int
    target_cognitive_skills: List[str]
    created_at: datetime

    class Config:
        from_attributes = True


class TaskSubmission(BaseModel):
    task_id: UUID
    student_answer: str
    reasoning_steps: List[Dict[str, Any]]
    # Each: {"step": 1, "description": "...", "logic_type": "deductive|inductive|abductive"}
    time_spent_seconds: float


class EvaluationResponse(BaseModel):
    attempt_id: UUID
    is_correct: bool
    correctness_score: float
    reasoning_depth_score: float
    reasoning_quality_score: float
    creativity_score: float
    efficiency_score: float
    overall_score: float
    feedback: Dict[str, Any]
    level_change: Optional[str] = None  # "promoted", "maintained", None


# ── Diagnostic Schemas ────────────────────────────────────

class DiagnosticQuestion(BaseModel):
    question_id: int
    domain: TaskDomain
    difficulty: float
    problem_statement: str
    options: Optional[List[str]] = None
    requires_reasoning: bool = True


class DiagnosticSubmission(BaseModel):
    answers: List[Dict[str, Any]]
    # Each: {"question_id": 1, "answer": "...", "reasoning": "..."}
    total_time_seconds: float


class DiagnosticResult(BaseModel):
    assigned_level: StudentLevel
    level_score: float
    cognitive_profile: CognitiveProfile
    strengths: List[str]
    weaknesses: List[str]
    recommended_domains: List[TaskDomain]
    reasoning_baseline: float


# ── Analytics Schemas ─────────────────────────────────────

class ProgressAnalytics(BaseModel):
    accuracy_over_time: List[Dict[str, Any]]
    reasoning_depth_over_time: List[Dict[str, Any]]
    time_to_solution_trend: List[Dict[str, Any]]
    knowledge_retention_rate: float
    level_progression: List[Dict[str, Any]]
    current_streak: int
    total_reasoning_steps: int
    domain_performance: Dict[str, float]


class MetricSnapshot(BaseModel):
    accuracy: float
    precision: float
    recall: float
    f1_score: float
    avg_reasoning_depth: float
    avg_time_to_solution: float
    knowledge_retention_rate: float
    adaptive_efficiency: float
    tasks_completed: int
    current_level: StudentLevel
    level_score: float


# ── Task Generation Request ──────────────────────────────

class TaskGenerationRequest(BaseModel):
    domain: Optional[TaskDomain] = None
    difficulty_override: Optional[float] = None
    focus_skills: Optional[List[str]] = None
