"""
Metrics Engine for EvoDB
=========================

Computes and stores longitudinal performance metrics.
Tracks accuracy, precision, recall, F1, reasoning depth,
and adaptive efficiency across time windows.
"""
import numpy as np
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from uuid import UUID
import logging

from sqlalchemy import select, func, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import TaskAttempt, PerformanceMetric, Task, Student

logger = logging.getLogger(__name__)


class MetricsEngine:
    """Computes comprehensive performance metrics for students."""

    @staticmethod
    async def compute_window_metrics(
        db: AsyncSession,
        student_id: UUID,
        window_hours: int = 24,
    ) -> Dict[str, float]:
        """
        Compute metrics for a specific time window.
        Uses classification-like metrics adapted for reasoning evaluation.
        """
        window_start = datetime.utcnow() - timedelta(hours=window_hours)

        result = await db.execute(
            select(TaskAttempt, Task)
            .join(Task, TaskAttempt.task_id == Task.id)
            .where(
                and_(
                    TaskAttempt.student_id == student_id,
                    TaskAttempt.completed_at >= window_start,
                )
            )
        )
        rows = result.all()

        if not rows:
            return {}

        attempts = [row[0] for row in rows]
        tasks = [row[1] for row in rows]

        # Core metrics
        n = len(attempts)
        correct = sum(1 for a in attempts if a.is_correct)
        accuracy = correct / n

        # Precision: of the ones we said are correct, how many truly are
        # (using correctness_score > 0.7 as threshold)
        predicted_correct = sum(
            1 for a in attempts if (a.correctness_score or 0) > 0.7
        )
        true_positive = sum(
            1 for a in attempts
            if (a.correctness_score or 0) > 0.7 and a.is_correct
        )
        precision = true_positive / max(predicted_correct, 1)

        # Recall: of the actually correct tasks, how many did we get
        recall = true_positive / max(correct, 1) if correct > 0 else 0

        # F1
        f1 = (
            2 * precision * recall / max(precision + recall, 1e-10)
            if (precision + recall) > 0
            else 0
        )

        # Reasoning metrics
        reasoning_depths = [a.reasoning_depth_score or 0 for a in attempts]
        reasoning_qualities = [a.reasoning_quality_score or 0 for a in attempts]

        # Time metrics
        times = [a.time_spent_seconds or 0 for a in attempts]

        # Difficulty metrics
        difficulties = [t.difficulty for t in tasks]
        scores = [a.overall_score or 0 for a in attempts]

        # Adaptive efficiency: performance relative to difficulty
        adaptive_efficiency = np.mean([
            s / max(d, 0.1) for s, d in zip(scores, difficulties)
        ]) if scores else 0

        metrics = {
            "accuracy": accuracy,
            "precision": precision,
            "recall": recall,
            "f1_score": f1,
            "avg_reasoning_depth": np.mean(reasoning_depths),
            "avg_reasoning_quality": np.mean(reasoning_qualities),
            "avg_time_to_solution": np.mean(times),
            "tasks_attempted": n,
            "tasks_completed": correct,
            "difficulty_level_avg": np.mean(difficulties),
            "adaptive_efficiency": min(adaptive_efficiency, 2.0),
        }

        return metrics

    @staticmethod
    async def store_metric_snapshot(
        db: AsyncSession,
        student_id: UUID,
        metrics: Dict[str, float],
        window_hours: int = 24,
    ):
        """Store a computed metric snapshot in the database."""
        if not metrics:
            return

        record = PerformanceMetric(
            student_id=student_id,
            window_start=datetime.utcnow() - timedelta(hours=window_hours),
            window_end=datetime.utcnow(),
            accuracy=metrics.get("accuracy", 0),
            precision=metrics.get("precision", 0),
            recall=metrics.get("recall", 0),
            f1_score=metrics.get("f1_score", 0),
            avg_reasoning_depth=metrics.get("avg_reasoning_depth", 0),
            avg_reasoning_quality=metrics.get("avg_reasoning_quality", 0),
            avg_time_to_solution=metrics.get("avg_time_to_solution", 0),
            tasks_attempted=metrics.get("tasks_attempted", 0),
            tasks_completed=metrics.get("tasks_completed", 0),
            difficulty_level_avg=metrics.get("difficulty_level_avg", 0),
            adaptive_efficiency=metrics.get("adaptive_efficiency", 0),
        )
        db.add(record)
        await db.commit()

    @staticmethod
    async def get_metric_history(
        db: AsyncSession,
        student_id: UUID,
        limit: int = 30,
    ) -> List[Dict[str, Any]]:
        """Get historical metric snapshots."""
        result = await db.execute(
            select(PerformanceMetric)
            .where(PerformanceMetric.student_id == student_id)
            .order_by(desc(PerformanceMetric.created_at))
            .limit(limit)
        )
        records = result.scalars().all()

        return [
            {
                "window_start": r.window_start.isoformat(),
                "window_end": r.window_end.isoformat(),
                "accuracy": r.accuracy,
                "precision": r.precision,
                "recall": r.recall,
                "f1_score": r.f1_score,
                "avg_reasoning_depth": r.avg_reasoning_depth,
                "avg_reasoning_quality": r.avg_reasoning_quality,
                "avg_time_to_solution": r.avg_time_to_solution,
                "tasks_attempted": r.tasks_attempted,
                "adaptive_efficiency": r.adaptive_efficiency,
            }
            for r in records
        ]

    @staticmethod
    async def compute_improvement_rate(
        db: AsyncSession,
        student_id: UUID,
        window_count: int = 5,
    ) -> float:
        """
        Compute the student's improvement rate across recent metric windows.
        Returns slope of the accuracy trend line.
        """
        result = await db.execute(
            select(PerformanceMetric.accuracy)
            .where(PerformanceMetric.student_id == student_id)
            .order_by(desc(PerformanceMetric.created_at))
            .limit(window_count)
        )
        accuracies = [row[0] for row in result.all() if row[0] is not None]

        if len(accuracies) < 2:
            return 0.0

        accuracies.reverse()  # chronological order
        x = np.arange(len(accuracies))
        slope = np.polyfit(x, accuracies, 1)[0]

        return slope
