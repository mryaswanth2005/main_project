"""
Evaluation Service
===================

Orchestrates the full evaluation pipeline:
Task generation → Student submission → Solver evaluation → EvoDB storage → Feedback
"""
from typing import Dict, List, Any, Optional
from uuid import UUID
from datetime import datetime
import logging

from sqlalchemy.ext.asyncio import AsyncSession

from agents.meta_cognitive import get_meta_cognitive_loop
from evodb.knowledge_base import EvoKnowledgeBase
from evodb.metrics import MetricsEngine
from services.adaptive_difficulty import AdaptiveDifficultyEngine

logger = logging.getLogger(__name__)

# Shared engine instance
difficulty_engine = AdaptiveDifficultyEngine()


async def generate_task_for_student(
    db: AsyncSession,
    student_id: UUID,
    domain: Optional[str] = None,
    difficulty_override: Optional[float] = None,
    focus_skills: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Generate an adaptive task for a student.
    Full pipeline: profile fetch → difficulty compute → challenger generate → store.
    """
    loop = get_meta_cognitive_loop()

    # Get student profile
    profile = await EvoKnowledgeBase.get_student_profile(db, student_id)
    if not profile:
        raise ValueError("Student not found")

    # Get recent performance for adaptive difficulty
    history = await EvoKnowledgeBase.get_student_task_history(db, student_id, limit=10)
    recent_performance = [
        {
            "overall_score": h.get("overall_score", 0),
            "correctness": 1 if h.get("is_correct") else 0,
            "reasoning_depth": h.get("reasoning_depth_score", 0),
            "difficulty": h.get("difficulty", 0.5),
            "time_spent": h.get("time_spent", 60),
        }
        for h in history
    ]

    # Compute adaptive difficulty
    if difficulty_override is not None:
        target_difficulty = difficulty_override
    else:
        target_difficulty = difficulty_engine.compute_difficulty(
            profile, recent_performance, domain
        )

    # Get recent accuracy for additional profile context
    recent_accuracy = await EvoKnowledgeBase.get_recent_accuracy(db, student_id)
    profile["recent_accuracy"] = recent_accuracy

    # Generate task via Challenger Agent
    task = loop.challenger.generate_task(
        student_profile=profile,
        target_difficulty=target_difficulty,
        target_domain=domain,
        focus_skills=focus_skills,
    )

    # Store task in EvoDB
    stored_task = await EvoKnowledgeBase.store_task(db, task)
    task["id"] = str(stored_task.id)

    return task


async def evaluate_submission(
    db: AsyncSession,
    student_id: UUID,
    task_id: UUID,
    student_answer: str,
    reasoning_steps: List[Dict[str, Any]],
    time_spent: float,
) -> Dict[str, Any]:
    """
    Evaluate a student's task submission through the full pipeline.
    """
    loop = get_meta_cognitive_loop()

    # Get student profile and task
    profile = await EvoKnowledgeBase.get_student_profile(db, student_id)
    if not profile:
        raise ValueError("Student not found")

    # Get task from database
    from sqlalchemy import select
    from database.models import Task
    result = await db.execute(select(Task).where(Task.id == task_id))
    task_record = result.scalar_one_or_none()
    if not task_record:
        raise ValueError("Task not found")

    task = {
        "id": str(task_record.id),
        "domain": task_record.domain.value,
        "difficulty": task_record.difficulty,
        "problem_statement": task_record.problem_statement,
        "reference_solution": task_record.reference_solution,
        "reasoning_steps_expected": task_record.reasoning_steps_expected,
        "target_cognitive_skills": task_record.target_cognitive_skills or [],
    }

    # Process through meta-cognitive loop
    result = loop.process_task_interaction(
        student_profile=profile,
        task=task,
        student_answer=student_answer,
        student_steps=reasoning_steps,
        time_spent=time_spent,
    )

    evaluation = result["evaluation"]
    student_updates = result["student_updates"]

    # Store attempt in EvoDB
    attempt = await EvoKnowledgeBase.store_attempt(
        db, student_id, task_id, evaluation,
        student_answer, reasoning_steps, time_spent,
    )

    # Update student profile
    await EvoKnowledgeBase.update_student_from_evaluation(
        db, student_id, student_updates
    )

    # Store reasoning trace in MongoDB
    await EvoKnowledgeBase.store_reasoning_trace(
        student_id=str(student_id),
        task_id=str(task_id),
        trace_data={
            "steps": reasoning_steps,
            "meta_analysis": evaluation.get("meta_analysis", {}),
        },
        reward_signal=evaluation.get("reward_signal", {}),
    )

    # Periodically compute metrics
    if loop.total_interactions % 5 == 0:
        metrics = await MetricsEngine.compute_window_metrics(db, student_id)
        if metrics:
            await MetricsEngine.store_metric_snapshot(db, student_id, metrics)

    return {
        "attempt_id": str(attempt.id),
        "is_correct": evaluation["is_correct"],
        "correctness_score": evaluation["correctness_score"],
        "reasoning_depth_score": evaluation["reasoning_depth_score"],
        "reasoning_quality_score": evaluation["reasoning_quality_score"],
        "creativity_score": evaluation["creativity_score"],
        "efficiency_score": evaluation["efficiency_score"],
        "overall_score": evaluation["overall_score"],
        "feedback": evaluation["feedback"],
        "level_change": student_updates.get("level_change"),
    }
