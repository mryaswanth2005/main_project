"""
Diagnostic API — Initial assessment endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from database.connection import get_db
from database.models import Student, StudentLevel
from database.schemas import DiagnosticSubmission, DiagnosticResult
from api.auth import get_current_student
from services.diagnostic_service import DiagnosticService

router = APIRouter(prefix="/api/diagnostic", tags=["Diagnostic"])

diagnostic_service = DiagnosticService()


@router.get("/questions")
async def get_diagnostic_questions(
    student: Student = Depends(get_current_student),
):
    """Get the diagnostic test questions."""
    if student.diagnostic_completed:
        raise HTTPException(
            status_code=400,
            detail="Diagnostic test already completed",
        )
    return {"questions": diagnostic_service.get_diagnostic_questions()}


@router.post("/submit", response_model=DiagnosticResult)
async def submit_diagnostic(
    submission: DiagnosticSubmission,
    student: Student = Depends(get_current_student),
    db: AsyncSession = Depends(get_db),
):
    """Submit diagnostic test answers and get level assignment."""
    if student.diagnostic_completed:
        raise HTTPException(
            status_code=400,
            detail="Diagnostic test already completed",
        )

    result = diagnostic_service.evaluate_diagnostic(
        answers=submission.answers,
        total_time=submission.total_time_seconds,
    )

    # Update student profile
    student.current_level = StudentLevel(result["assigned_level"])
    student.level_score = result["level_score"]
    student.cognitive_profile = result["cognitive_profile"]
    student.difficulty_comfort_zone = result["estimated_ability"]
    student.diagnostic_completed = True
    student.preferred_domains = result.get("recommended_domains", [])

    await db.commit()

    return result
