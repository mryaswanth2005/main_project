"""
Meta-Cognitive Reinforcement Loop
===================================

Orchestrates the self-improvement cycle for both agents.
This is the "brain" that ties the R-Zero framework, self-play,
and EvoDB together to create continuous autonomous evolution.

The loop operates on three timescales:
1. Per-task: Real-time evaluation and feedback
2. Per-session: Student performance aggregation and difficulty adjustment
3. Per-epoch: Agent self-play tournament and model evolution
"""
import numpy as np
from typing import Dict, List, Any, Optional
from datetime import datetime
import logging
import asyncio

from agents.r_zero.framework import RZeroFramework
from agents.r_zero.self_play import SelfPlayEngine
from agents.r_zero.reward_model import RewardModel
from agents.challenger_agent import ChallengerAgent
from agents.solver_agent import SolverAgent
from config import settings

logger = logging.getLogger(__name__)


class MetaCognitiveLoop:
    """
    Central orchestrator for the self-evolving learning system.

    Implements a three-level meta-cognitive loop:

    Level 1 — Task Level (per interaction):
      Student submits → Solver evaluates → Feedback generated → EvoDB updated

    Level 2 — Session Level (periodic):
      Aggregate performance → Update student model → Adjust difficulty →
      Retrain adaptive parameters

    Level 3 — Evolution Level (epoch):
      Self-play tournament → Update agent models → Evolve R-Zero weights →
      Log evolution in EvoDB
    """

    def __init__(self):
        self.r_zero = RZeroFramework()
        self.challenger = ChallengerAgent(self.r_zero)
        self.solver = SolverAgent(self.r_zero)
        self.self_play_engine = SelfPlayEngine()
        self.reward_model = RewardModel()

        self.epoch = 0
        self.total_interactions = 0
        self.performance_buffer: List[Dict] = []

        logger.info("Meta-Cognitive Loop initialized")

    # ── Level 1: Task-Level Processing ────────────────────

    def process_task_interaction(
        self,
        student_profile: Dict[str, Any],
        task: Dict[str, Any],
        student_answer: str,
        student_steps: List[Dict[str, Any]],
        time_spent: float,
    ) -> Dict[str, Any]:
        """
        Process a single task interaction through the meta-cognitive loop.

        This is the primary entry point for student-facing interactions.
        """
        self.total_interactions += 1

        # Solver evaluates the submission
        evaluation = self.solver.evaluate_submission(
            task, student_answer, student_steps, time_spent
        )

        # Compute R-Zero reward for the reasoning trace
        r_zero_trace = self.r_zero.generate_reasoning_trace(task)
        reward = self.r_zero.compute_reward(
            r_zero_trace,
            evaluation["is_correct"],
            evaluation["correctness_score"],
        )

        # Update student model recommendations
        student_updates = self._compute_student_updates(
            student_profile, evaluation, task
        )

        # Buffer for session-level processing
        self.performance_buffer.append({
            "student_id": student_profile.get("id"),
            "task_id": task.get("id"),
            "overall_score": evaluation["overall_score"],
            "reasoning_depth": evaluation["reasoning_depth_score"],
            "correctness": evaluation["correctness_score"],
            "difficulty": task.get("difficulty", 0.5),
            "domain": task.get("domain", "logic"),
            "reward": reward,
            "timestamp": datetime.utcnow().isoformat(),
        })

        return {
            "evaluation": evaluation,
            "r_zero_reward": reward,
            "student_updates": student_updates,
            "interaction_number": self.total_interactions,
        }

    def _compute_student_updates(
        self,
        student_profile: Dict,
        evaluation: Dict,
        task: Dict,
    ) -> Dict[str, Any]:
        """Compute recommended updates to student model based on evaluation."""
        updates = {}

        overall = evaluation["overall_score"]
        current_level_score = student_profile.get("level_score", 0.0)
        current_difficulty = student_profile.get("difficulty_comfort_zone", 0.3)

        # Level score update (exponential moving average)
        new_level_score = 0.7 * current_level_score + 0.3 * (overall * 100)
        updates["level_score"] = new_level_score

        # Difficulty comfort zone update
        if overall > 0.7:
            updates["difficulty_comfort_zone"] = min(
                current_difficulty + 0.02, 0.95
            )
        elif overall < 0.3:
            updates["difficulty_comfort_zone"] = max(
                current_difficulty - 0.02, 0.1
            )
        else:
            updates["difficulty_comfort_zone"] = current_difficulty

        # Learning velocity (rate of improvement)
        if len(self.performance_buffer) >= 5:
            recent_scores = [
                p["overall_score"]
                for p in self.performance_buffer[-5:]
            ]
            trend = np.polyfit(range(len(recent_scores)), recent_scores, 1)[0]
            updates["learning_velocity"] = max(0.5, min(2.0, 1.0 + trend * 10))

        # Reasoning depth average
        updates["reasoning_depth_avg"] = evaluation["reasoning_depth_score"]

        # Level promotion check
        level_thresholds = {
            "beginner": 30,
            "elementary": 50,
            "intermediate": 70,
            "advanced": 85,
            "expert": 100,
        }
        current_level = student_profile.get("current_level", "beginner")
        levels = list(level_thresholds.keys())
        current_idx = levels.index(current_level) if current_level in levels else 0

        if current_idx < len(levels) - 1:
            next_level = levels[current_idx + 1]
            if new_level_score >= level_thresholds[next_level]:
                updates["current_level"] = next_level
                updates["level_change"] = "promoted"
                logger.info(
                    f"Student promoted: {current_level} → {next_level}"
                )
            else:
                updates["level_change"] = None
        else:
            updates["level_change"] = None

        # Cognitive profile updates based on task domain performance
        domain = task.get("domain", "logic")
        cognitive = student_profile.get("cognitive_profile", {})
        domain_skill_map = {
            "mathematics": ["logical", "analytical"],
            "logic": ["logical", "analytical"],
            "science": ["analytical", "creative"],
            "critical_thinking": ["verbal", "analytical"],
            "abstract_reasoning": ["abstract", "spatial"],
        }
        for skill in domain_skill_map.get(domain, []):
            old_val = cognitive.get(skill, 0.5)
            cognitive[skill] = 0.8 * old_val + 0.2 * overall
        updates["cognitive_profile"] = cognitive

        return updates

    # ── Level 2: Session-Level Aggregation ────────────────

    def session_aggregate(
        self, student_id: str
    ) -> Dict[str, Any]:
        """
        Aggregate session performance for a student.
        Called periodically or at end of study session.
        """
        student_data = [
            p for p in self.performance_buffer
            if p.get("student_id") == student_id
        ]

        if not student_data:
            return {"aggregated": False}

        # Compute session metrics
        metrics = {
            "accuracy": np.mean([
                1 if p["correctness"] > 0.7 else 0 for p in student_data
            ]),
            "avg_reasoning_depth": np.mean([
                p["reasoning_depth"] for p in student_data
            ]),
            "avg_overall_score": np.mean([
                p["overall_score"] for p in student_data
            ]),
            "tasks_attempted": len(student_data),
            "avg_difficulty": np.mean([
                p["difficulty"] for p in student_data
            ]),
            "avg_reward": np.mean([
                p["reward"] for p in student_data
            ]),
            "domain_distribution": {},
        }

        # Domain breakdown
        for p in student_data:
            domain = p.get("domain", "unknown")
            if domain not in metrics["domain_distribution"]:
                metrics["domain_distribution"][domain] = []
            metrics["domain_distribution"][domain].append(p["overall_score"])

        for domain in metrics["domain_distribution"]:
            scores = metrics["domain_distribution"][domain]
            metrics["domain_distribution"][domain] = {
                "count": len(scores),
                "avg_score": np.mean(scores),
            }

        # Compute improvement rate
        if len(student_data) >= 4:
            first_half = student_data[: len(student_data) // 2]
            second_half = student_data[len(student_data) // 2:]
            improvement = np.mean([p["overall_score"] for p in second_half]) - \
                         np.mean([p["overall_score"] for p in first_half])
            metrics["improvement_rate"] = improvement
        else:
            metrics["improvement_rate"] = 0.0

        return {"aggregated": True, "metrics": metrics}

    # ── Level 3: Evolution Level ──────────────────────────

    def run_evolution_epoch(
        self, num_matches: int = None
    ) -> Dict[str, Any]:
        """
        Run a full evolution epoch:
        1. Self-play tournament between Challenger and Solver
        2. Update R-Zero framework based on results
        3. Evolve agent parameters
        """
        num_matches = num_matches or settings.RZERO_SELF_PLAY_ITERATIONS
        self.epoch += 1

        logger.info(f"Starting evolution epoch {self.epoch} with {num_matches} matches")

        # Run self-play tournament
        tournament = self.self_play_engine.run_tournament(
            num_matches=num_matches,
            challenger_generate_fn=self.challenger.generate_for_self_play,
            solver_reason_fn=self.solver.reason_for_self_play,
            reward_compute_fn=self.solver.compute_self_play_rewards,
            challenger_version=self.challenger.version,
            solver_version=self.solver.version,
        )

        # Extract training data
        training_data = self.self_play_engine.get_training_data(last_n=num_matches)

        # Train R-Zero
        tasks = [d["task"] for d in training_data]
        traces = []
        rewards = []
        for d in training_data:
            trace = self.r_zero.generate_reasoning_trace(d["task"])
            traces.append(trace)
            rewards.append(d["solver_reward"])

        train_metrics = self.r_zero.train_step(tasks, traces, rewards)

        # Evolve R-Zero parameters
        evolution = self.r_zero.evolve(
            self.performance_buffer + [train_metrics]
        )

        # Adapt reward model weights
        self.reward_model.adapt_weights(
            [{"student_improvement": d["solver_reward"]} for d in training_data]
        )

        # Update agent versions
        self.challenger.version = f"1.{self.epoch}.0"
        self.solver.version = f"1.{self.epoch}.0"

        epoch_result = {
            "epoch": self.epoch,
            "tournament_summary": {
                "total_matches": tournament.total_matches,
                "solver_wins": tournament.solver_wins,
                "challenger_wins": tournament.challenger_wins,
                "avg_difficulty": tournament.avg_difficulty,
                "avg_solver_reward": tournament.avg_solver_reward,
            },
            "training_metrics": train_metrics,
            "evolution": evolution,
            "self_play_stats": self.self_play_engine.get_stats(),
            "new_challenger_version": self.challenger.version,
            "new_solver_version": self.solver.version,
        }

        logger.info(
            f"Epoch {self.epoch} complete: "
            f"solver_winrate={tournament.solver_wins / max(tournament.total_matches, 1):.2f}"
        )

        return epoch_result

    def get_system_status(self) -> Dict[str, Any]:
        """Get overall system health and status."""
        return {
            "epoch": self.epoch,
            "total_interactions": self.total_interactions,
            "buffer_size": len(self.performance_buffer),
            "challenger_stats": self.challenger.get_stats(),
            "solver_stats": self.solver.get_stats(),
            "self_play_stats": self.self_play_engine.get_stats(),
            "r_zero_iteration": self.r_zero.iteration,
        }


# Global singleton (initialized on app startup)
meta_cognitive_loop: Optional[MetaCognitiveLoop] = None


def get_meta_cognitive_loop() -> MetaCognitiveLoop:
    global meta_cognitive_loop
    if meta_cognitive_loop is None:
        meta_cognitive_loop = MetaCognitiveLoop()
    return meta_cognitive_loop
