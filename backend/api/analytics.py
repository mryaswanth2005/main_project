"""
Analytics API — Progress tracking and visualization endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from database.connection import get_db
from database.models import Student
from database.schemas import ProgressAnalytics, MetricSnapshot
from api.auth import get_current_student
from evodb.knowledge_base import EvoKnowledgeBase
from evodb.metrics import MetricsEngine
from evodb.retention import RetentionTracker
from agents.meta_cognitive import get_meta_cognitive_loop

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get("/progress", response_model=ProgressAnalytics)
async def get_progress(
    days: int = 30,
    student: Student = Depends(get_current_student),
    db: AsyncSession = Depends(get_db),
):
    """Get comprehensive progress analytics."""
    # Accuracy over time
    accuracy_data = await EvoKnowledgeBase.get_accuracy_over_time(
        db, student.id, window_days=days
    )

    # Domain performance
    domain_perf = await EvoKnowledgeBase.get_domain_performance(db, student.id)

    # Metric history
    metric_history = await MetricsEngine.get_metric_history(db, student.id, limit=days)

    # Retention data
    retention = await RetentionTracker.get_retention_data(db, student.id)

    # Task history for streak calculation
    history = await EvoKnowledgeBase.get_student_task_history(
        db, student.id, limit=50
    )

    # Build analytics response
    reasoning_depth_over_time = [
        {"date": m["window_start"][:10], "value": m["avg_reasoning_depth"]}
        for m in metric_history
    ]
    time_to_solution_trend = [
        {"date": m["window_start"][:10], "value": m["avg_time_to_solution"]}
        for m in metric_history
    ]
    level_progression = [
        {"date": m["window_start"][:10], "accuracy": m["accuracy"]}
        for m in metric_history
    ]

    # Streak: consecutive days with activity
    streak = _calculate_streak(history)

    # Total reasoning steps
    total_steps = sum(
        h.get("reasoning_depth_score", 0) * 10 for h in history  # approximate
    )

    return ProgressAnalytics(
        accuracy_over_time=accuracy_data,
        reasoning_depth_over_time=reasoning_depth_over_time,
        time_to_solution_trend=time_to_solution_trend,
        knowledge_retention_rate=retention.get("overall_retention_rate", 0),
        level_progression=level_progression,
        current_streak=streak,
        total_reasoning_steps=int(total_steps),
        domain_performance={
            k: v.get("avg_score", 0) if isinstance(v, dict) else v
            for k, v in domain_perf.items()
        },
    )


@router.get("/metrics", response_model=MetricSnapshot)
async def get_current_metrics(
    student: Student = Depends(get_current_student),
    db: AsyncSession = Depends(get_db),
):
    """Get current metric snapshot."""
    metrics = await MetricsEngine.compute_window_metrics(
        db, student.id, window_hours=168  # last 7 days
    )

    if not metrics:
        return MetricSnapshot(
            accuracy=0, precision=0, recall=0, f1_score=0,
            avg_reasoning_depth=0, avg_time_to_solution=0,
            knowledge_retention_rate=0, adaptive_efficiency=0,
            tasks_completed=0,
            current_level=student.current_level,
            level_score=student.level_score,
        )

    retention = await RetentionTracker.get_retention_data(db, student.id)

    return MetricSnapshot(
        accuracy=metrics.get("accuracy", 0),
        precision=metrics.get("precision", 0),
        recall=metrics.get("recall", 0),
        f1_score=metrics.get("f1_score", 0),
        avg_reasoning_depth=metrics.get("avg_reasoning_depth", 0),
        avg_time_to_solution=metrics.get("avg_time_to_solution", 0),
        knowledge_retention_rate=retention.get("overall_retention_rate", 0),
        adaptive_efficiency=metrics.get("adaptive_efficiency", 0),
        tasks_completed=metrics.get("tasks_completed", 0),
        current_level=student.current_level,
        level_score=student.level_score,
    )


@router.get("/retention")
async def get_retention(
    student: Student = Depends(get_current_student),
    db: AsyncSession = Depends(get_db),
):
    """Get knowledge retention analysis."""
    return await RetentionTracker.get_retention_data(db, student.id)


@router.get("/system-status")
async def get_system_status():
    """Get AI system status (agent versions, evolution state)."""
    loop = get_meta_cognitive_loop()
    return loop.get_system_status()


@router.post("/trigger-evolution")
async def trigger_evolution(num_matches: int = 20):
    """Manually trigger an agent evolution epoch (admin endpoint)."""
    loop = get_meta_cognitive_loop()
    result = loop.run_evolution_epoch(num_matches=num_matches)
    return result


def _calculate_streak(history: list) -> int:
    """Calculate consecutive days with activity."""
    if not history:
        return 0

    from datetime import datetime, timedelta
    dates = set()
    for h in history:
        if h.get("completed_at"):
            try:
                d = datetime.fromisoformat(h["completed_at"]).date()
                dates.add(d)
            except (ValueError, TypeError):
                pass

    if not dates:
        return 0

    today = datetime.utcnow().date()
    streak = 0
    current = today
    while current in dates:
        streak += 1
        current -= timedelta(days=1)

    return streak
