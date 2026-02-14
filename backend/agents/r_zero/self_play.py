"""
R-Zero Self-Play Engine
========================

Implements self-play between Challenger and Solver agents.
The Challenger generates increasingly difficult tasks while the Solver
attempts to reason through them. Both improve through competition.

This is the core evolution mechanism — no human data required.
"""
import torch
import numpy as np
from typing import Dict, List, Any, Tuple, Optional
from dataclasses import dataclass, field
from datetime import datetime
import logging
import copy

from config import settings

logger = logging.getLogger(__name__)


@dataclass
class SelfPlayMatch:
    """Record of a single self-play match between challenger and solver."""
    match_id: int
    challenger_version: str
    solver_version: str
    task: Dict[str, Any]
    solver_trace: Dict[str, Any]
    challenger_reward: float
    solver_reward: float
    winner: str  # "challenger" if solver fails, "solver" if solver succeeds
    difficulty: float
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass
class TournamentResult:
    """Summary of a self-play tournament."""
    total_matches: int
    challenger_wins: int
    solver_wins: int
    avg_difficulty: float
    avg_solver_reward: float
    avg_challenger_reward: float
    difficulty_progression: List[float]
    matches: List[SelfPlayMatch] = field(default_factory=list)


class SelfPlayEngine:
    """
    Orchestrates self-play tournaments between Challenger and Solver agents.

    In each match:
    1. Challenger generates a task at a target difficulty
    2. Solver attempts to reason through the task
    3. Both receive rewards based on outcome
    4. Difficulty adjusts based on solver performance

    This creates an adversarial curriculum:
    - Challenger learns to create harder, more targeted tasks
    - Solver learns to reason through increasingly difficult problems
    """

    def __init__(self, initial_difficulty: float = 0.3):
        self.current_difficulty = initial_difficulty
        self.match_history: List[SelfPlayMatch] = []
        self.match_counter = 0
        self.elo_challenger = 1000.0
        self.elo_solver = 1000.0
        self.difficulty_bounds = (0.1, 0.95)

    def adjust_difficulty(
        self, solver_success_rate: float, window: int = 10
    ) -> float:
        """
        Adaptive difficulty using a PID-like controller.
        Target: solver succeeds ~60% of the time (zone of proximal development).
        """
        target_success = 0.6
        error = solver_success_rate - target_success

        # Proportional adjustment
        kp = 0.1
        adjustment = -kp * error  # increase difficulty if solver succeeding too much

        # Derivative adjustment (rate of change)
        if len(self.match_history) >= window * 2:
            recent = self.match_history[-window:]
            older = self.match_history[-window * 2 : -window]
            recent_rate = sum(1 for m in recent if m.winner == "solver") / window
            older_rate = sum(1 for m in older if m.winner == "solver") / window
            kd = 0.05
            adjustment += -kd * (recent_rate - older_rate)

        self.current_difficulty = np.clip(
            self.current_difficulty + adjustment,
            self.difficulty_bounds[0],
            self.difficulty_bounds[1],
        )

        return self.current_difficulty

    def update_elo(
        self, challenger_won: bool, k_factor: float = 32.0
    ) -> Tuple[float, float]:
        """Update ELO ratings for both agents after a match."""
        expected_c = 1 / (
            1 + 10 ** ((self.elo_solver - self.elo_challenger) / 400)
        )
        expected_s = 1 - expected_c

        actual_c = 1.0 if challenger_won else 0.0
        actual_s = 1.0 - actual_c

        self.elo_challenger += k_factor * (actual_c - expected_c)
        self.elo_solver += k_factor * (actual_s - expected_s)

        return self.elo_challenger, self.elo_solver

    def run_match(
        self,
        challenger_generate_fn,
        solver_reason_fn,
        reward_compute_fn,
        challenger_version: str = "v1",
        solver_version: str = "v1",
    ) -> SelfPlayMatch:
        """
        Execute a single self-play match.

        Args:
            challenger_generate_fn: callable(difficulty) -> task_dict
            solver_reason_fn: callable(task) -> (trace, answer, confidence)
            reward_compute_fn: callable(trace, task) -> (solver_reward, challenger_reward)
        """
        self.match_counter += 1

        # Challenger generates task
        task = challenger_generate_fn(self.current_difficulty)

        # Solver attempts to reason through it
        trace, answer, confidence = solver_reason_fn(task)

        # Compute rewards
        solver_reward, challenger_reward = reward_compute_fn(trace, task)

        # Determine winner
        solver_succeeded = solver_reward > 0.5
        winner = "solver" if solver_succeeded else "challenger"

        # Update ELO
        self.update_elo(challenger_won=not solver_succeeded)

        match = SelfPlayMatch(
            match_id=self.match_counter,
            challenger_version=challenger_version,
            solver_version=solver_version,
            task=task,
            solver_trace=trace,
            challenger_reward=challenger_reward,
            solver_reward=solver_reward,
            winner=winner,
            difficulty=self.current_difficulty,
        )

        self.match_history.append(match)

        # Adjust difficulty
        recent_matches = self.match_history[-10:]
        if len(recent_matches) >= 5:
            success_rate = sum(
                1 for m in recent_matches if m.winner == "solver"
            ) / len(recent_matches)
            self.adjust_difficulty(success_rate)

        logger.info(
            f"Match {self.match_counter}: winner={winner}, "
            f"difficulty={self.current_difficulty:.3f}, "
            f"elo_c={self.elo_challenger:.0f}, elo_s={self.elo_solver:.0f}"
        )

        return match

    def run_tournament(
        self,
        num_matches: int,
        challenger_generate_fn,
        solver_reason_fn,
        reward_compute_fn,
        challenger_version: str = "v1",
        solver_version: str = "v1",
    ) -> TournamentResult:
        """Run a full tournament of N matches."""
        logger.info(f"Starting tournament with {num_matches} matches")

        matches = []
        for i in range(num_matches):
            match = self.run_match(
                challenger_generate_fn,
                solver_reason_fn,
                reward_compute_fn,
                challenger_version,
                solver_version,
            )
            matches.append(match)

        challenger_wins = sum(1 for m in matches if m.winner == "challenger")
        solver_wins = num_matches - challenger_wins

        result = TournamentResult(
            total_matches=num_matches,
            challenger_wins=challenger_wins,
            solver_wins=solver_wins,
            avg_difficulty=np.mean([m.difficulty for m in matches]),
            avg_solver_reward=np.mean([m.solver_reward for m in matches]),
            avg_challenger_reward=np.mean([m.challenger_reward for m in matches]),
            difficulty_progression=[m.difficulty for m in matches],
            matches=matches,
        )

        logger.info(
            f"Tournament complete: solver_wins={solver_wins}/{num_matches}, "
            f"avg_difficulty={result.avg_difficulty:.3f}"
        )

        return result

    def get_training_data(
        self, last_n: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Extract training data from match history for agent updates.
        Returns tasks, traces, and rewards for both agents.
        """
        matches = self.match_history[-last_n:] if last_n else self.match_history

        training_data = []
        for match in matches:
            training_data.append(
                {
                    "task": match.task,
                    "trace": match.solver_trace,
                    "solver_reward": match.solver_reward,
                    "challenger_reward": match.challenger_reward,
                    "difficulty": match.difficulty,
                    "winner": match.winner,
                }
            )

        return training_data

    def get_stats(self) -> Dict[str, Any]:
        """Get current self-play statistics."""
        if not self.match_history:
            return {"total_matches": 0}

        recent = self.match_history[-20:]
        return {
            "total_matches": len(self.match_history),
            "current_difficulty": self.current_difficulty,
            "elo_challenger": self.elo_challenger,
            "elo_solver": self.elo_solver,
            "recent_solver_winrate": sum(
                1 for m in recent if m.winner == "solver"
            ) / len(recent),
            "difficulty_trend": [m.difficulty for m in recent],
            "reward_trend": [m.solver_reward for m in recent],
        }
