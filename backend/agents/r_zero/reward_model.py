"""
R-Zero Reward Model
====================

Multi-dimensional reward computation for reasoning traces.
Evaluates reasoning along orthogonal axes without relying on
ground-truth labels — enabling zero-shot reward signals.
"""
import numpy as np
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class RewardSignal:
    """Decomposed reward across multiple reasoning dimensions."""
    depth_reward: float = 0.0
    coherence_reward: float = 0.0
    diversity_reward: float = 0.0
    efficiency_reward: float = 0.0
    metacognition_reward: float = 0.0
    correctness_reward: float = 0.0
    total: float = 0.0

    def to_dict(self) -> Dict[str, float]:
        return {
            "depth_reward": self.depth_reward,
            "coherence_reward": self.coherence_reward,
            "diversity_reward": self.diversity_reward,
            "efficiency_reward": self.efficiency_reward,
            "metacognition_reward": self.metacognition_reward,
            "correctness_reward": self.correctness_reward,
            "total": self.total,
        }


class RewardModel:
    """
    Computes intrinsic rewards for reasoning traces without human annotations.

    The reward model operates on the structure and quality of reasoning,
    not on whether the final answer matches a ground truth. This enables
    zero-shot generalization across domains.

    Reward Dimensions:
    1. Depth: Longer, deeper reasoning chains = higher reward
    2. Coherence: Steps should logically follow from previous steps
    3. Diversity: Using multiple reasoning types (deductive, inductive, etc.)
    4. Efficiency: Reaching conclusions without excessive redundancy
    5. Metacognition: Self-reflection and self-correction signals
    6. Correctness: Partial credit for final answer quality
    """

    def __init__(
        self,
        depth_weight: float = 0.25,
        coherence_weight: float = 0.20,
        diversity_weight: float = 0.15,
        efficiency_weight: float = 0.10,
        metacognition_weight: float = 0.15,
        correctness_weight: float = 0.15,
    ):
        self.weights = {
            "depth": depth_weight,
            "coherence": coherence_weight,
            "diversity": diversity_weight,
            "efficiency": efficiency_weight,
            "metacognition": metacognition_weight,
            "correctness": correctness_weight,
        }
        assert abs(sum(self.weights.values()) - 1.0) < 0.01, "Weights must sum to 1.0"

    def compute_depth_reward(
        self, steps: List[Dict], max_expected_depth: int = 10
    ) -> float:
        """
        Reward based on reasoning depth. Uses a logarithmic scale to
        encourage deeper thinking without rewarding infinite chains.
        """
        n = len(steps)
        if n == 0:
            return 0.0

        # Logarithmic saturation: diminishing returns after expected depth
        normalized_depth = np.log1p(n) / np.log1p(max_expected_depth)
        return min(normalized_depth, 1.0)

    def compute_coherence_reward(self, steps: List[Dict]) -> float:
        """
        Measure logical coherence between consecutive steps.
        Checks that each step references or builds on previous steps.
        """
        if len(steps) < 2:
            return 0.5  # single step gets neutral coherence

        coherence_scores = []
        for i in range(1, len(steps)):
            curr = steps[i]
            prev = steps[i - 1]

            score = 0.0

            # Check parent reference
            if curr.get("parent_step") == prev.get("step"):
                score += 0.4

            # Logic type progression reward
            valid_progressions = {
                ("deductive", "deductive"): 0.3,
                ("inductive", "deductive"): 0.3,
                ("deductive", "inductive"): 0.2,
                ("abductive", "deductive"): 0.3,
                ("analogical", "deductive"): 0.2,
            }
            pair = (prev.get("logic_type", ""), curr.get("logic_type", ""))
            score += valid_progressions.get(pair, 0.1)

            # Confidence consistency (shouldn't wildly fluctuate)
            conf_diff = abs(
                curr.get("confidence", 0.5) - prev.get("confidence", 0.5)
            )
            score += max(0, 0.3 - conf_diff)

            coherence_scores.append(min(score, 1.0))

        return np.mean(coherence_scores)

    def compute_diversity_reward(self, steps: List[Dict]) -> float:
        """
        Reward using diverse reasoning types within a single chain.
        Encourages multi-modal thinking.
        """
        all_types = {"deductive", "inductive", "abductive", "analogical", "spatial"}
        used_types = set(s.get("logic_type", "") for s in steps)
        valid_used = used_types & all_types

        if not valid_used:
            return 0.0

        # Bonus for using 3+ types
        base = len(valid_used) / len(all_types)
        bonus = 0.2 if len(valid_used) >= 3 else 0.0

        return min(base + bonus, 1.0)

    def compute_efficiency_reward(
        self, steps: List[Dict], task_difficulty: float = 0.5
    ) -> float:
        """
        Balance between thoroughness and efficiency.
        Penalize excessive steps for easy problems, reward thoroughness for hard ones.
        """
        n = len(steps)
        expected_steps = max(2, int(task_difficulty * 10))

        if n == 0:
            return 0.0

        ratio = n / expected_steps
        if ratio < 0.5:
            return 0.3  # too brief
        elif ratio < 1.5:
            return 1.0  # optimal range
        elif ratio < 3.0:
            return max(0.3, 1.0 - (ratio - 1.5) * 0.4)  # diminishing
        else:
            return 0.2  # excessive

    def compute_metacognition_reward(self, steps: List[Dict]) -> float:
        """
        Reward self-reflection and self-correction behaviors.
        These indicate higher-order thinking.
        """
        if not steps:
            return 0.0

        reflection_count = sum(
            1 for s in steps if s.get("meta_reflection") is not None
        )
        backtrack_count = sum(
            1 for s in steps if "backtrack" in s.get("description", "")
        )

        # Reflection reward (up to 3 reflections)
        reflection_score = min(reflection_count / 3.0, 1.0) * 0.6

        # Self-correction reward (1-2 backtracks is good)
        if 1 <= backtrack_count <= 2:
            correction_score = 0.4
        elif backtrack_count == 0:
            correction_score = 0.1
        else:
            correction_score = max(0.0, 0.4 - (backtrack_count - 2) * 0.1)

        return reflection_score + correction_score

    def compute_correctness_reward(
        self, is_correct: bool, partial_score: float = 0.0
    ) -> float:
        """
        Correctness component — intentionally weighted lower than reasoning.
        """
        if is_correct:
            return 1.0
        return partial_score * 0.5  # partial credit

    def compute_total_reward(
        self,
        steps: List[Dict],
        is_correct: bool = False,
        partial_score: float = 0.0,
        task_difficulty: float = 0.5,
        max_expected_depth: int = 10,
    ) -> RewardSignal:
        """
        Compute the full decomposed reward signal for a reasoning trace.
        """
        signal = RewardSignal()
        signal.depth_reward = self.compute_depth_reward(steps, max_expected_depth)
        signal.coherence_reward = self.compute_coherence_reward(steps)
        signal.diversity_reward = self.compute_diversity_reward(steps)
        signal.efficiency_reward = self.compute_efficiency_reward(steps, task_difficulty)
        signal.metacognition_reward = self.compute_metacognition_reward(steps)
        signal.correctness_reward = self.compute_correctness_reward(
            is_correct, partial_score
        )

        signal.total = (
            self.weights["depth"] * signal.depth_reward
            + self.weights["coherence"] * signal.coherence_reward
            + self.weights["diversity"] * signal.diversity_reward
            + self.weights["efficiency"] * signal.efficiency_reward
            + self.weights["metacognition"] * signal.metacognition_reward
            + self.weights["correctness"] * signal.correctness_reward
        )

        return signal

    def adapt_weights(self, performance_history: List[Dict[str, float]]):
        """
        Self-evolve reward weights based on what dimensions correlate
        with actual student improvement.
        """
        if len(performance_history) < 10:
            return

        recent = performance_history[-20:]

        # Check which reward dimensions correlate with improvement
        for dim in self.weights:
            dim_values = [p.get(f"{dim}_reward", 0) for p in recent]
            improvement = [p.get("student_improvement", 0) for p in recent]

            if len(dim_values) > 5:
                correlation = np.corrcoef(dim_values, improvement)[0, 1]
                if not np.isnan(correlation):
                    # Increase weight for positively correlated dimensions
                    adjustment = correlation * 0.02
                    self.weights[dim] = np.clip(
                        self.weights[dim] + adjustment, 0.05, 0.40
                    )

        # Re-normalize
        total = sum(self.weights.values())
        for dim in self.weights:
            self.weights[dim] /= total

        logger.info(f"Reward weights adapted: {self.weights}")
