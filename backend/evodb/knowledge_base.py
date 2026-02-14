"""
EvoDB — Evolutionary Knowledge Base
=====================================

The longitudinal brain of the system. Stores and retrieves:
- Student learning trajectories
- Reasoning traces (in MongoDB for flexibility)
- Task outcomes and difficulty calibration data
- Agent evolution logs
- Performance metrics over time

Combines PostgreSQL (structured relational data) with
MongoDB (flexible document store for reasoning traces).
"""
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from uuid import UUID
import logging

from sqlalchemy import select, func, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import (
    Student, Task, TaskAttempt, PerformanceMetric,
    AgentEvolution, StudentLevel, TaskDomain, TaskStatus
)
from database.connection import get_mongo

logger = logging.getLogger(__name__)


class EvoKnowledgeBase:
    """
    Unified interface to the EvoDB system.
    Provides high-level operations across both PostgreSQL and MongoDB.
    """

    # ── Student Operations ────────────────────────────────

    @staticmethod
    async def get_student_profile(
        db: AsyncSession, student_id: UUID
    ) -> Optional[Dict[str, Any]]:
        """Get complete student profile for agent consumption."""
        result = await db.execute(
            select(Student).where(Student.id == student_id)
        )
        student = result.scalar_one_or_none()
        if not student:
            return None

        return {
            "id": str(student.id),
            "username": student.username,
            "current_level": student.current_level.value,
            "level_score": student.level_score,
            "reasoning_depth_avg": student.reasoning_depth_avg,
            "total_tasks_completed": student.total_tasks_completed,
            "cognitive_profile": student.cognitive_profile or {},
            "difficulty_comfort_zone": student.difficulty_comfort_zone,
            "learning_velocity": student.learning_velocity,
            "preferred_domains": student.preferred_domains or [],
            "diagnostic_completed": student.diagnostic_completed,
        }

    @staticmethod
    async def update_student_from_evaluation(
        db: AsyncSession,
        student_id: UUID,
        updates: Dict[str, Any],
    ):
        """Apply evaluation-derived updates to student profile."""
        result = await db.execute(
            select(Student).where(Student.id == student_id)
        )
        student = result.scalar_one_or_none()
        if not student:
            return

        if "level_score" in updates:
            student.level_score = updates["level_score"]
        if "current_level" in updates:
            student.current_level = StudentLevel(updates["current_level"])
        if "difficulty_comfort_zone" in updates:
            student.difficulty_comfort_zone = updates["difficulty_comfort_zone"]
        if "learning_velocity" in updates:
            student.learning_velocity = updates["learning_velocity"]
        if "reasoning_depth_avg" in updates:
            student.reasoning_depth_avg = (
                0.7 * student.reasoning_depth_avg +
                0.3 * updates["reasoning_depth_avg"]
            )
        if "cognitive_profile" in updates:
            current = student.cognitive_profile or {}
            current.update(updates["cognitive_profile"])
            student.cognitive_profile = current

        student.total_tasks_completed += 1
        student.last_active = datetime.utcnow()

        await db.commit()

    # ── Task Operations ───────────────────────────────────

    @staticmethod
    async def store_task(
        db: AsyncSession, task_data: Dict[str, Any]
    ) -> Task:
        """Store a generated task in PostgreSQL."""
        task = Task(
            domain=TaskDomain(task_data["domain"]),
            difficulty=task_data["difficulty"],
            title=task_data["title"],
            problem_statement=task_data["problem_statement"],
            constraints=task_data.get("constraints", []),
            hints=task_data.get("hints", []),
            reference_solution=task_data.get("reference_solution", ""),
            reasoning_steps_expected=task_data.get("reasoning_steps_expected", 3),
            solution_paths_count=task_data.get("solution_paths_count", 1),
            challenger_version=task_data.get("challenger_version", "1.0.0"),
            generation_params=task_data.get("generation_params", {}),
            target_cognitive_skills=task_data.get("target_cognitive_skills", []),
        )
        db.add(task)
        await db.commit()
        await db.refresh(task)
        return task

    @staticmethod
    async def get_student_task_history(
        db: AsyncSession,
        student_id: UUID,
        limit: int = 20,
    ) -> List[Dict[str, Any]]:
        """Get recent task attempts for a student."""
        result = await db.execute(
            select(TaskAttempt, Task)
            .join(Task, TaskAttempt.task_id == Task.id)
            .where(TaskAttempt.student_id == student_id)
            .order_by(desc(TaskAttempt.completed_at))
            .limit(limit)
        )
        rows = result.all()

        history = []
        for attempt, task in rows:
            history.append({
                "attempt_id": str(attempt.id),
                "task_id": str(task.id),
                "domain": task.domain.value,
                "difficulty": task.difficulty,
                "title": task.title,
                "overall_score": attempt.overall_score,
                "is_correct": attempt.is_correct,
                "reasoning_depth_score": attempt.reasoning_depth_score,
                "time_spent": attempt.time_spent_seconds,
                "completed_at": attempt.completed_at.isoformat() if attempt.completed_at else None,
            })

        return history

    # ── Task Attempt Operations ───────────────────────────

    @staticmethod
    async def store_attempt(
        db: AsyncSession,
        student_id: UUID,
        task_id: UUID,
        evaluation: Dict[str, Any],
        student_answer: str,
        reasoning_steps: List[Dict],
        time_spent: float,
    ) -> TaskAttempt:
        """Store a complete task attempt with evaluation results."""
        attempt = TaskAttempt(
            student_id=student_id,
            task_id=task_id,
            student_answer=student_answer,
            reasoning_steps_provided=reasoning_steps,
            is_correct=evaluation["is_correct"],
            correctness_score=evaluation["correctness_score"],
            reasoning_depth_score=evaluation["reasoning_depth_score"],
            reasoning_quality_score=evaluation["reasoning_quality_score"],
            creativity_score=evaluation["creativity_score"],
            efficiency_score=evaluation["efficiency_score"],
            overall_score=evaluation["overall_score"],
            feedback=evaluation["feedback"],
            started_at=datetime.utcnow() - timedelta(seconds=time_spent),
            completed_at=datetime.utcnow(),
            time_spent_seconds=time_spent,
        )
        db.add(attempt)
        await db.commit()
        await db.refresh(attempt)
        return attempt

    # ── Reasoning Trace Operations (MongoDB) ──────────────

    @staticmethod
    async def store_reasoning_trace(
        student_id: str,
        task_id: str,
        trace_data: Dict[str, Any],
        reward_signal: Dict[str, float],
    ):
        """Store detailed reasoning trace in MongoDB."""
        mongo = get_mongo()
        if mongo is None:
            logger.warning("MongoDB not available, skipping trace storage")
            return

        document = {
            "student_id": student_id,
            "task_id": task_id,
            "trace": trace_data,
            "reward_signal": reward_signal,
            "timestamp": datetime.utcnow(),
        }
        await mongo.reasoning_traces.insert_one(document)

    @staticmethod
    async def get_reasoning_traces(
        student_id: str,
        limit: int = 10,
    ) -> List[Dict]:
        """Retrieve recent reasoning traces for a student."""
        mongo = get_mongo()
        if mongo is None:
            return []

        cursor = mongo.reasoning_traces.find(
            {"student_id": student_id}
        ).sort("timestamp", -1).limit(limit)

        traces = []
        async for doc in cursor:
            doc["_id"] = str(doc["_id"])
            traces.append(doc)

        return traces

    # ── Agent Evolution Operations ────────────────────────

    @staticmethod
    async def log_agent_evolution(
        db: AsyncSession,
        agent_type: str,
        iteration: int,
        version: str,
        metrics: Dict[str, float],
    ):
        """Log an agent evolution event."""
        evolution = AgentEvolution(
            agent_type=agent_type,
            iteration=iteration,
            version=version,
            task_quality_score=metrics.get("task_quality", 0),
            evaluation_accuracy=metrics.get("evaluation_accuracy", 0),
            reasoning_depth_capability=metrics.get("reasoning_depth", 0),
            self_play_win_rate=metrics.get("win_rate", 0),
            exploration_score=metrics.get("exploration", 0),
            exploitation_score=metrics.get("exploitation", 0),
            hyperparameters=metrics.get("hyperparameters", {}),
        )
        db.add(evolution)
        await db.commit()

    @staticmethod
    async def get_evolution_history(
        db: AsyncSession,
        agent_type: str,
        limit: int = 50,
    ) -> List[Dict]:
        """Get evolution history for an agent."""
        result = await db.execute(
            select(AgentEvolution)
            .where(AgentEvolution.agent_type == agent_type)
            .order_by(desc(AgentEvolution.iteration))
            .limit(limit)
        )
        records = result.scalars().all()

        return [
            {
                "iteration": r.iteration,
                "version": r.version,
                "task_quality_score": r.task_quality_score,
                "evaluation_accuracy": r.evaluation_accuracy,
                "self_play_win_rate": r.self_play_win_rate,
                "created_at": r.created_at.isoformat(),
            }
            for r in records
        ]

    # ── Analytics Queries ─────────────────────────────────

    @staticmethod
    async def get_accuracy_over_time(
        db: AsyncSession,
        student_id: UUID,
        window_days: int = 30,
    ) -> List[Dict]:
        """Get accuracy trend over time."""
        cutoff = datetime.utcnow() - timedelta(days=window_days)
        result = await db.execute(
            select(
                func.date(TaskAttempt.completed_at).label("date"),
                func.avg(TaskAttempt.correctness_score).label("accuracy"),
                func.avg(TaskAttempt.reasoning_depth_score).label("reasoning_depth"),
                func.avg(TaskAttempt.overall_score).label("overall"),
                func.count().label("count"),
            )
            .where(
                and_(
                    TaskAttempt.student_id == student_id,
                    TaskAttempt.completed_at >= cutoff,
                )
            )
            .group_by(func.date(TaskAttempt.completed_at))
            .order_by(func.date(TaskAttempt.completed_at))
        )

        return [
            {
                "date": str(row.date),
                "accuracy": row.accuracy,
                "reasoning_depth": row.reasoning_depth,
                "overall": row.overall,
                "tasks": row.count,
            }
            for row in result.all()
        ]

    @staticmethod
    async def get_domain_performance(
        db: AsyncSession,
        student_id: UUID,
    ) -> Dict[str, float]:
        """Get average performance by domain."""
        result = await db.execute(
            select(
                Task.domain,
                func.avg(TaskAttempt.overall_score).label("avg_score"),
                func.count().label("count"),
            )
            .join(Task, TaskAttempt.task_id == Task.id)
            .where(TaskAttempt.student_id == student_id)
            .group_by(Task.domain)
        )

        return {
            row.domain.value: {"avg_score": row.avg_score, "count": row.count}
            for row in result.all()
        }

    @staticmethod
    async def get_recent_accuracy(
        db: AsyncSession,
        student_id: UUID,
        last_n: int = 10,
    ) -> float:
        """Get accuracy from last N attempts."""
        result = await db.execute(
            select(TaskAttempt.correctness_score)
            .where(TaskAttempt.student_id == student_id)
            .order_by(desc(TaskAttempt.completed_at))
            .limit(last_n)
        )
        scores = [row[0] for row in result.all() if row[0] is not None]
        return sum(1 for s in scores if s > 0.7) / max(len(scores), 1)
