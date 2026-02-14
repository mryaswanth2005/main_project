"""
Adaptive Difficulty Engine
============================

Implements a multi-factor adaptive difficulty algorithm that keeps students
in their Zone of Proximal Development (ZPD) — the sweet spot where tasks
are challenging enough to promote growth but not so hard as to cause frustration.

Algorithm: Modified Item Response Theory (IRT) + Bayesian Knowledge Tracing
"""
import numpy as np
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


class AdaptiveDifficultyEngine:
    """
    Computes optimal task difficulty for each student using:
    1. Current ability estimate (θ)
    2. Recent performance trajectory
    3. Cognitive load theory principles
    4. Zone of Proximal Development targeting
    5. Emotional state inference (frustration/boredom detection)
    """

    # ZPD parameters
    ZPD_LOWER = 0.55  # minimum success probability in ZPD
    ZPD_UPPER = 0.75  # maximum success probability in ZPD
    ZPD_TARGET = 0.65  # ideal success probability

    def __init__(self):
        self.ability_estimates: Dict[str, float] = {}  # student_id -> θ

    def compute_difficulty(
        self,
        student_profile: Dict[str, Any],
        recent_performance: List[Dict[str, Any]],
        target_domain: Optional[str] = None,
    ) -> float:
        """
        Compute optimal difficulty for the next task.

        Uses a Bayesian approach:
        - Prior: student's current level and comfort zone
        - Evidence: recent performance data
        - Posterior: updated difficulty estimate
        """
        student_id = student_profile.get("id", "unknown")

        # Step 1: Estimate current ability (θ)
        ability = self._estimate_ability(student_profile, recent_performance)
        self.ability_estimates[student_id] = ability

        # Step 2: Apply IRT to find optimal difficulty
        target_difficulty = self._irt_optimal_difficulty(ability)

        # Step 3: Adjust for trajectory (momentum)
        trajectory_adjustment = self._compute_trajectory(recent_performance)
        target_difficulty += trajectory_adjustment

        # Step 4: Adjust for emotional state
        emotional_adjustment = self._infer_emotional_adjustment(recent_performance)
        target_difficulty += emotional_adjustment

        # Step 5: Domain-specific adjustment
        if target_domain:
            domain_adjustment = self._domain_adjustment(
                student_profile, target_domain
            )
            target_difficulty += domain_adjustment

        # Clamp to valid range
        final_difficulty = np.clip(target_difficulty, 0.05, 0.95)

        logger.info(
            f"Adaptive difficulty for {student_id}: "
            f"ability={ability:.3f}, target={final_difficulty:.3f}, "
            f"trajectory={trajectory_adjustment:+.3f}, "
            f"emotional={emotional_adjustment:+.3f}"
        )

        return final_difficulty

    def _estimate_ability(
        self,
        profile: Dict,
        recent: List[Dict],
    ) -> float:
        """
        Estimate student ability using Maximum Likelihood Estimation.
        Combines profile data with recent performance.
        """
        # Prior from profile
        level_ability = {
            "beginner": 0.2,
            "elementary": 0.35,
            "intermediate": 0.5,
            "advanced": 0.7,
            "expert": 0.85,
        }
        prior = level_ability.get(
            profile.get("current_level", "beginner"), 0.3
        )

        if not recent:
            return prior

        # Likelihood from recent performance (weighted by recency)
        n = len(recent)
        weights = np.exp(np.linspace(-1, 0, n))  # more weight to recent
        weights /= weights.sum()

        performance_scores = []
        for p in recent:
            # Composite score: reasoning-weighted
            score = (
                0.3 * p.get("correctness", 0)
                + 0.4 * p.get("reasoning_depth", 0)
                + 0.3 * p.get("overall_score", 0)
            )
            # Adjust for difficulty (harder tasks mean higher ability)
            difficulty = p.get("difficulty", 0.5)
            ability_estimate = score * (0.5 + difficulty)
            performance_scores.append(ability_estimate)

        evidence = np.average(performance_scores, weights=weights)

        # Bayesian update: 60% evidence, 40% prior
        posterior = 0.6 * evidence + 0.4 * prior

        return np.clip(posterior, 0.05, 0.95)

    def _irt_optimal_difficulty(self, ability: float) -> float:
        """
        Using Item Response Theory (2PL model):
        P(correct | θ, b) = 1 / (1 + exp(-a(θ - b)))

        Find b (difficulty) such that P(correct) = ZPD_TARGET.

        Solving: ZPD_TARGET = 1/(1+exp(-a(θ-b)))
        → b = θ - (1/a) * ln(ZPD_TARGET/(1-ZPD_TARGET))
        """
        a = 1.7  # discrimination parameter
        target_p = self.ZPD_TARGET

        logit = np.log(target_p / (1 - target_p))
        optimal_b = ability - logit / a

        return np.clip(optimal_b, 0.05, 0.95)

    def _compute_trajectory(
        self, recent: List[Dict]
    ) -> float:
        """
        Compute performance trajectory adjustment.
        If improving: increase difficulty slightly
        If declining: decrease difficulty
        """
        if len(recent) < 3:
            return 0.0

        scores = [p.get("overall_score", 0.5) for p in recent[-5:]]
        x = np.arange(len(scores))
        slope = np.polyfit(x, scores, 1)[0]

        # Scale slope to difficulty adjustment
        # Positive slope (improving) → increase difficulty
        # Negative slope (declining) → decrease difficulty
        adjustment = np.clip(slope * 0.5, -0.08, 0.08)

        return adjustment

    def _infer_emotional_adjustment(
        self, recent: List[Dict]
    ) -> float:
        """
        Infer frustration/boredom from behavioral signals:
        - Frustration: rapid decline in scores, very short times (giving up)
        - Boredom: very high scores, very fast completion
        - Flow: steady performance, moderate times
        """
        if len(recent) < 3:
            return 0.0

        last_3 = recent[-3:]
        scores = [p.get("overall_score", 0.5) for p in last_3]
        times = [p.get("time_spent", 60) for p in last_3]

        avg_score = np.mean(scores)
        avg_time = np.mean(times)
        score_trend = scores[-1] - scores[0]

        # Frustration detection: low scores + declining + fast times (giving up)
        if avg_score < 0.3 and score_trend < -0.1 and avg_time < 30:
            return -0.10  # significantly easier

        # Frustration: low scores + slow times (struggling)
        if avg_score < 0.3 and avg_time > 300:
            return -0.08  # easier

        # Boredom detection: very high scores + fast times
        if avg_score > 0.85 and avg_time < 30:
            return 0.08  # harder

        # Flow state: no adjustment
        return 0.0

    def _domain_adjustment(
        self, profile: Dict, domain: str
    ) -> float:
        """
        Adjust difficulty based on domain-specific performance.
        Harder in strong domains, easier in weak ones.
        """
        cognitive = profile.get("cognitive_profile", {})

        domain_skills = {
            "mathematics": ["logical", "analytical"],
            "logic": ["logical", "analytical"],
            "science": ["analytical", "creative"],
            "critical_thinking": ["verbal", "analytical"],
            "abstract_reasoning": ["abstract", "spatial"],
        }

        skills = domain_skills.get(domain, [])
        if not skills:
            return 0.0

        avg_skill = np.mean([cognitive.get(s, 0.5) for s in skills])

        # Stronger skill → higher difficulty offset
        return (avg_skill - 0.5) * 0.1

    def get_difficulty_report(
        self,
        student_id: str,
        recent_performance: List[Dict],
    ) -> Dict[str, Any]:
        """Generate a detailed difficulty analysis report."""
        ability = self.ability_estimates.get(student_id, 0.5)

        return {
            "estimated_ability": ability,
            "recent_avg_score": np.mean([
                p.get("overall_score", 0) for p in recent_performance
            ]) if recent_performance else 0,
            "trajectory": self._compute_trajectory(recent_performance),
            "emotional_state": self._classify_emotional_state(recent_performance),
            "zpd_range": {
                "lower": self.ZPD_LOWER,
                "upper": self.ZPD_UPPER,
                "target": self.ZPD_TARGET,
            },
        }

    def _classify_emotional_state(self, recent: List[Dict]) -> str:
        if len(recent) < 3:
            return "neutral"

        last_3 = recent[-3:]
        avg_score = np.mean([p.get("overall_score", 0.5) for p in last_3])
        avg_time = np.mean([p.get("time_spent", 60) for p in last_3])

        if avg_score < 0.3 and avg_time < 30:
            return "frustrated_giving_up"
        if avg_score < 0.3 and avg_time > 300:
            return "struggling"
        if avg_score > 0.85 and avg_time < 30:
            return "bored"
        if 0.5 <= avg_score <= 0.8:
            return "flow"
        return "neutral"
