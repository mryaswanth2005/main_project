"""
Knowledge Retention Tracker
=============================

Implements spaced repetition and retention analytics.
Tracks how well students retain learned concepts over time
by periodically revisiting previously mastered topics.
"""
import numpy as np
from typing import Dict, List, Any
from datetime import datetime, timedelta
from uuid import UUID
import logging

from sqlalchemy import select, func, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import TaskAttempt, Task, TaskDomain

logger = logging.getLogger(__name__)


class RetentionTracker:
    """
    Tracks knowledge retention using spaced repetition principles.

    The forgetting curve follows: R(t) = e^(-t/S)
    Where:
      R = retention probability
      t = time since last review
      S = stability (how well the concept is learned)
    """

    # Stability multipliers for each performance level
    STABILITY_MAP = {
        "excellent": 2.5,    # score > 0.8
        "good": 2.0,         # score > 0.6
        "moderate": 1.5,     # score > 0.4
        "poor": 0.8,         # score <= 0.4
    }

    @staticmethod
    def compute_retention_probability(
        days_since_review: float,
        stability: float = 1.0,
    ) -> float:
        """
        Compute expected retention probability using exponential decay.
        """
        return np.exp(-days_since_review / max(stability, 0.1))

    @staticmethod
    async def get_retention_data(
        db: AsyncSession,
        student_id: UUID,
    ) -> Dict[str, Any]:
        """
        Compute retention metrics per domain.
        Returns estimated retention probability and recommended review topics.
        """
        # Get most recent attempts per domain
        result = await db.execute(
            select(
                Task.domain,
                func.max(TaskAttempt.completed_at).label("last_attempt"),
                func.avg(TaskAttempt.overall_score).label("avg_score"),
                func.count().label("attempt_count"),
            )
            .join(Task, TaskAttempt.task_id == Task.id)
            .where(TaskAttempt.student_id == student_id)
            .group_by(Task.domain)
        )

        now = datetime.utcnow()
        retention_data = {}
        review_needed = []

        for row in result.all():
            if row.last_attempt is None:
                continue

            days_since = (now - row.last_attempt).total_seconds() / 86400

            # Compute stability based on performance
            avg_score = row.avg_score or 0
            if avg_score > 0.8:
                stability = RetentionTracker.STABILITY_MAP["excellent"]
            elif avg_score > 0.6:
                stability = RetentionTracker.STABILITY_MAP["good"]
            elif avg_score > 0.4:
                stability = RetentionTracker.STABILITY_MAP["moderate"]
            else:
                stability = RetentionTracker.STABILITY_MAP["poor"]

            # Scale stability by number of attempts (more practice = better retention)
            stability *= min(1 + np.log1p(row.attempt_count) * 0.3, 3.0)

            retention_prob = RetentionTracker.compute_retention_probability(
                days_since, stability
            )

            domain_name = row.domain.value if hasattr(row.domain, "value") else str(row.domain)
            retention_data[domain_name] = {
                "retention_probability": retention_prob,
                "days_since_last_review": days_since,
                "stability": stability,
                "avg_score": avg_score,
                "attempt_count": row.attempt_count,
            }

            # Flag domains needing review (retention < 70%)
            if retention_prob < 0.7:
                review_needed.append({
                    "domain": domain_name,
                    "retention": retention_prob,
                    "urgency": "high" if retention_prob < 0.4 else "medium",
                })

        # Sort review recommendations by urgency
        review_needed.sort(key=lambda x: x["retention"])

        # Overall retention rate
        if retention_data:
            overall_retention = np.mean([
                d["retention_probability"] for d in retention_data.values()
            ])
        else:
            overall_retention = 0.0

        return {
            "domain_retention": retention_data,
            "overall_retention_rate": overall_retention,
            "review_needed": review_needed,
            "spaced_repetition_score": min(overall_retention * 1.2, 1.0),
        }

    @staticmethod
    def compute_optimal_review_interval(
        current_stability: float,
        target_retention: float = 0.85,
    ) -> float:
        """
        Compute the optimal number of days before next review.
        Solve: target = e^(-t/S) → t = -S * ln(target)
        """
        if target_retention <= 0 or target_retention >= 1:
            return 1.0

        interval = -current_stability * np.log(target_retention)
        return max(0.5, interval)  # minimum 12 hours
