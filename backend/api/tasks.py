"""
Task API — Generation, submission, and evaluation endpoints.
"""
from uuid import UUID
from typing import Optional, List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from database.connection import get_db
from database.models import Student
from database.schemas import (
    TaskResponse, TaskSubmission, EvaluationResponse, TaskGenerationRequest,
)
from api.auth import get_current_student
from services.evaluation_service import generate_task_for_student, evaluate_submission
from evodb.knowledge_base import EvoKnowledgeBase

router = APIRouter(prefix="/api/tasks", tags=["Tasks"])


@router.post("/generate", response_model=TaskResponse)
async def generate_task(
    request: TaskGenerationRequest = TaskGenerationRequest(),
    student: Student = Depends(get_current_student),
    db: AsyncSession = Depends(get_db),
):
    """Generate a new adaptive task for the current student."""
    if not student.diagnostic_completed:
        raise HTTPException(
            status_code=400,
            detail="Please complete the diagnostic test first",
        )

    try:
        task = await generate_task_for_student(
            db=db,
            student_id=student.id,
            domain=request.domain.value if request.domain else None,
            difficulty_override=request.difficulty_override,
            focus_skills=request.focus_skills,
        )
        return task
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/submit", response_model=EvaluationResponse)
async def submit_task(
    submission: TaskSubmission,
    student: Student = Depends(get_current_student),
    db: AsyncSession = Depends(get_db),
):
    """Submit a task solution for evaluation."""
    try:
        result = await evaluate_submission(
            db=db,
            student_id=student.id,
            task_id=submission.task_id,
            student_answer=submission.student_answer,
            reasoning_steps=submission.reasoning_steps,
            time_spent=submission.time_spent_seconds,
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/history")
async def get_task_history(
    limit: int = 20,
    student: Student = Depends(get_current_student),
    db: AsyncSession = Depends(get_db),
):
    """Get the student's task history."""
    history = await EvoKnowledgeBase.get_student_task_history(
        db, student.id, limit=limit
    )
    return {"history": history}
