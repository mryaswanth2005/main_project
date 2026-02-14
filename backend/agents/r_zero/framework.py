"""
R-Zero Framework: Self-Evolving Reasoning Engine
=================================================

Core framework implementing reinforcement learning for reasoning without
human-annotated datasets. The system learns through self-play, rewarding
reasoning depth and quality over memorized answers.

Key Principles:
  1. Zero-shot generalization — no domain-specific training data
  2. Reasoning-first rewards — depth of thought > correctness alone
  3. Self-play evolution — agents improve by competing against themselves
  4. Meta-cognitive loops — agents reflect on their own reasoning
"""
import torch
import torch.nn as nn
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime
import json
import logging

from config import settings

logger = logging.getLogger(__name__)


@dataclass
class ReasoningState:
    """Represents a state in the reasoning process."""
    step: int
    description: str
    logic_type: str  # deductive, inductive, abductive, analogical
    confidence: float
    parent_step: Optional[int] = None
    children_steps: List[int] = field(default_factory=list)
    meta_reflection: Optional[str] = None


@dataclass
class ReasoningTrace:
    """Complete trace of a reasoning process."""
    task_id: str
    steps: List[ReasoningState] = field(default_factory=list)
    total_depth: int = 0
    branching_factor: float = 0.0
    backtrack_count: int = 0
    final_confidence: float = 0.0
    timestamp: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> Dict:
        return {
            "task_id": self.task_id,
            "steps": [
                {
                    "step": s.step,
                    "description": s.description,
                    "logic_type": s.logic_type,
                    "confidence": s.confidence,
                    "parent_step": s.parent_step,
                    "meta_reflection": s.meta_reflection,
                }
                for s in self.steps
            ],
            "total_depth": self.total_depth,
            "branching_factor": self.branching_factor,
            "backtrack_count": self.backtrack_count,
            "final_confidence": self.final_confidence,
            "timestamp": self.timestamp.isoformat(),
        }


class ReasoningNetwork(nn.Module):
    """
    Neural network that learns to produce reasoning chains.
    Architecture: Transformer-based encoder with reasoning head.
    """

    def __init__(
        self,
        input_dim: int = 256,
        hidden_dim: int = 512,
        num_heads: int = 8,
        num_layers: int = 4,
        reasoning_dim: int = 128,
        max_steps: int = 10,
    ):
        super().__init__()
        self.input_dim = input_dim
        self.hidden_dim = hidden_dim
        self.max_steps = max_steps

        # Task encoder
        self.task_encoder = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.LayerNorm(hidden_dim),
            nn.GELU(),
            nn.Linear(hidden_dim, hidden_dim),
        )

        # Reasoning transformer
        encoder_layer = nn.TransformerEncoderLayer(
            d_model=hidden_dim,
            nhead=num_heads,
            dim_feedforward=hidden_dim * 4,
            dropout=0.1,
            activation="gelu",
            batch_first=True,
        )
        self.reasoning_transformer = nn.TransformerEncoder(
            encoder_layer, num_layers=num_layers
        )

        # Step predictor — decides next reasoning action
        self.step_predictor = nn.Sequential(
            nn.Linear(hidden_dim, reasoning_dim),
            nn.GELU(),
            nn.Linear(reasoning_dim, 5),  # 5 actions: extend, branch, backtrack, conclude, reflect
        )

        # Confidence estimator
        self.confidence_head = nn.Sequential(
            nn.Linear(hidden_dim, reasoning_dim),
            nn.GELU(),
            nn.Linear(reasoning_dim, 1),
            nn.Sigmoid(),
        )

        # Depth reward predictor (auxiliary task)
        self.depth_value_head = nn.Sequential(
            nn.Linear(hidden_dim, reasoning_dim),
            nn.GELU(),
            nn.Linear(reasoning_dim, 1),
        )

    def forward(
        self, task_embedding: torch.Tensor, reasoning_history: torch.Tensor
    ) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """
        Forward pass through reasoning network.

        Args:
            task_embedding: (batch, input_dim) encoded task representation
            reasoning_history: (batch, seq_len, hidden_dim) previous reasoning steps

        Returns:
            action_logits: (batch, 5) next action probabilities
            confidence: (batch, 1) current confidence
            value: (batch, 1) estimated reasoning value
        """
        # Encode task
        task_hidden = self.task_encoder(task_embedding).unsqueeze(1)  # (B, 1, H)

        # Combine with reasoning history
        if reasoning_history.size(1) > 0:
            sequence = torch.cat([task_hidden, reasoning_history], dim=1)
        else:
            sequence = task_hidden

        # Apply reasoning transformer
        reasoned = self.reasoning_transformer(sequence)

        # Use last token for predictions
        last_state = reasoned[:, -1, :]  # (B, H)

        action_logits = self.step_predictor(last_state)
        confidence = self.confidence_head(last_state)
        value = self.depth_value_head(last_state)

        return action_logits, confidence, value


class RZeroFramework:
    """
    R-Zero: Reinforcement Learning for Zero-Shot Reasoning

    This framework enables AI agents to evolve their reasoning capabilities
    through self-play and reinforcement learning, without requiring
    human-annotated training data.

    The framework operates on three principles:
    1. Reasoning is a sequential decision process (MDP)
    2. Reward signals come from reasoning quality, not answer correctness alone
    3. Agents improve through self-play tournaments
    """

    def __init__(self):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.reasoning_network = ReasoningNetwork().to(self.device)
        self.optimizer = torch.optim.AdamW(
            self.reasoning_network.parameters(), lr=1e-4, weight_decay=0.01
        )
        self.iteration = 0
        self.evolution_history: List[Dict] = []

        # Reward weights from config
        self.reasoning_weight = settings.RZERO_REWARD_REASONING_WEIGHT
        self.correctness_weight = settings.RZERO_REWARD_CORRECTNESS_WEIGHT

        logger.info(f"R-Zero Framework initialized on {self.device}")

    def encode_task(self, task: Dict[str, Any]) -> torch.Tensor:
        """
        Encode a task into a fixed-size embedding.
        Uses a deterministic hash-based encoding for zero-shot generalization.
        """
        # Create a feature vector from task properties
        features = np.zeros(256)

        # Difficulty as a feature
        features[0] = task.get("difficulty", 0.5)

        # Domain encoding (one-hot in first 10 dims)
        domain_map = {
            "mathematics": 1, "logic": 2, "science": 3,
            "language": 4, "critical_thinking": 5, "abstract_reasoning": 6,
        }
        domain_idx = domain_map.get(task.get("domain", "logic"), 0)
        features[domain_idx + 1] = 1.0

        # Reasoning depth expected
        features[10] = task.get("reasoning_steps_expected", 3) / 10.0

        # Hash the problem statement for unique encoding
        problem = task.get("problem_statement", "")
        for i, char in enumerate(problem[:200]):
            features[20 + (i % 236)] += ord(char) / 1000.0

        # Normalize
        norm = np.linalg.norm(features)
        if norm > 0:
            features = features / norm

        return torch.FloatTensor(features).unsqueeze(0).to(self.device)

    def generate_reasoning_trace(
        self, task: Dict[str, Any], max_steps: Optional[int] = None
    ) -> ReasoningTrace:
        """
        Generate a complete reasoning trace for a given task using the
        learned reasoning network.
        """
        max_steps = max_steps or settings.RZERO_REASONING_DEPTH
        trace = ReasoningTrace(task_id=task.get("id", "unknown"))

        task_embedding = self.encode_task(task)
        reasoning_history = torch.zeros(1, 0, 512).to(self.device)

        self.reasoning_network.eval()
        with torch.no_grad():
            for step_num in range(max_steps):
                action_logits, confidence, value = self.reasoning_network(
                    task_embedding, reasoning_history
                )

                # Sample action
                action_probs = torch.softmax(action_logits, dim=-1)
                action = torch.multinomial(action_probs, 1).item()

                # Action mapping: 0=extend, 1=branch, 2=backtrack, 3=conclude, 4=reflect
                action_names = ["extend", "branch", "backtrack", "conclude", "reflect"]
                logic_types = ["deductive", "inductive", "abductive", "deductive", "analogical"]

                state = ReasoningState(
                    step=step_num + 1,
                    description=f"{action_names[action]}_step_{step_num + 1}",
                    logic_type=logic_types[action],
                    confidence=confidence.item(),
                    parent_step=step_num if step_num > 0 else None,
                )

                if action == 4:  # reflect
                    state.meta_reflection = f"Reviewing reasoning chain at step {step_num + 1}"

                trace.steps.append(state)

                # Update reasoning history (use task encoder output as proxy)
                step_embedding = self.reasoning_network.task_encoder(
                    task_embedding + torch.randn_like(task_embedding) * 0.1
                ).unsqueeze(1)
                reasoning_history = torch.cat(
                    [reasoning_history, step_embedding], dim=1
                )

                if action == 2:  # backtrack
                    trace.backtrack_count += 1

                if action == 3:  # conclude
                    break

        trace.total_depth = len(trace.steps)
        trace.final_confidence = trace.steps[-1].confidence if trace.steps else 0.0
        if trace.total_depth > 0:
            branch_count = sum(1 for s in trace.steps if "branch" in s.description)
            trace.branching_factor = branch_count / trace.total_depth

        return trace

    def compute_reward(
        self,
        trace: ReasoningTrace,
        is_correct: bool,
        correctness_score: float,
    ) -> float:
        """
        Compute the R-Zero reward signal.
        Rewards reasoning depth and quality MORE than final correctness.

        Reward = α * reasoning_reward + β * correctness_reward

        Where α > β (reasoning-first philosophy).
        """
        # Reasoning reward components
        depth_reward = min(trace.total_depth / settings.RZERO_REASONING_DEPTH, 1.0)

        # Diversity of reasoning types
        logic_types_used = set(s.logic_type for s in trace.steps)
        diversity_reward = len(logic_types_used) / 5.0  # 5 possible types

        # Meta-reflection bonus
        reflection_count = sum(1 for s in trace.steps if s.meta_reflection)
        reflection_reward = min(reflection_count / 3.0, 1.0)

        # Backtracking penalty (too much = unfocused, some = good self-correction)
        backtrack_ratio = trace.backtrack_count / max(trace.total_depth, 1)
        backtrack_penalty = max(0, backtrack_ratio - 0.3) * 2  # penalize > 30%

        # Confidence calibration (reward when confidence matches correctness)
        calibration = 1.0 - abs(trace.final_confidence - correctness_score)

        # Combined reasoning reward
        reasoning_reward = (
            0.35 * depth_reward
            + 0.25 * diversity_reward
            + 0.15 * reflection_reward
            + 0.15 * calibration
            - 0.10 * backtrack_penalty
        )

        # Total reward
        total_reward = (
            self.reasoning_weight * reasoning_reward
            + self.correctness_weight * correctness_score
        )

        return np.clip(total_reward, 0.0, 1.0)

    def train_step(
        self,
        tasks: List[Dict],
        traces: List[ReasoningTrace],
        rewards: List[float],
    ) -> Dict[str, float]:
        """
        Single training step using REINFORCE with baseline.
        """
        self.reasoning_network.train()
        total_loss = 0.0
        policy_losses = []
        value_losses = []

        for task, trace, reward in zip(tasks, traces, rewards):
            task_embedding = self.encode_task(task)
            reasoning_history = torch.zeros(1, 0, 512).to(self.device)

            for step in trace.steps:
                action_logits, confidence, value = self.reasoning_network(
                    task_embedding, reasoning_history
                )

                # Policy gradient loss
                action_probs = torch.softmax(action_logits, dim=-1)
                advantage = reward - value.item()

                # Determine action index from step description
                action_map = {"extend": 0, "branch": 1, "backtrack": 2, "conclude": 3, "reflect": 4}
                action_name = step.description.split("_step_")[0]
                action_idx = action_map.get(action_name, 0)

                log_prob = torch.log(action_probs[0, action_idx] + 1e-8)
                policy_loss = -log_prob * advantage
                policy_losses.append(policy_loss)

                # Value loss
                value_target = torch.FloatTensor([reward]).to(self.device)
                value_loss = nn.functional.mse_loss(value.squeeze(), value_target)
                value_losses.append(value_loss)

                # Update reasoning history
                step_embedding = self.reasoning_network.task_encoder(
                    task_embedding
                ).unsqueeze(1)
                reasoning_history = torch.cat(
                    [reasoning_history, step_embedding.detach()], dim=1
                )

        if policy_losses:
            total_policy_loss = torch.stack(policy_losses).mean()
            total_value_loss = torch.stack(value_losses).mean()
            loss = total_policy_loss + 0.5 * total_value_loss

            self.optimizer.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(self.reasoning_network.parameters(), 1.0)
            self.optimizer.step()

            self.iteration += 1
            metrics = {
                "policy_loss": total_policy_loss.item(),
                "value_loss": total_value_loss.item(),
                "total_loss": loss.item(),
                "avg_reward": np.mean(rewards),
                "iteration": self.iteration,
            }

            logger.info(f"R-Zero train step {self.iteration}: loss={loss.item():.4f}")
            return metrics

        return {"policy_loss": 0, "value_loss": 0, "total_loss": 0, "avg_reward": 0}

    def evolve(self, performance_history: List[Dict]) -> Dict[str, Any]:
        """
        Trigger an evolution step: adjust hyperparameters and architecture
        based on accumulated performance data.
        """
        if not performance_history:
            return {"evolved": False, "reason": "no_data"}

        # Analyze trends
        recent = performance_history[-10:]
        avg_reward = np.mean([p.get("avg_reward", 0) for p in recent])
        reward_trend = np.polyfit(
            range(len(recent)),
            [p.get("avg_reward", 0) for p in recent],
            1,
        )[0]

        evolution_record = {
            "iteration": self.iteration,
            "avg_reward": avg_reward,
            "reward_trend": reward_trend,
            "timestamp": datetime.utcnow().isoformat(),
            "changes": [],
        }

        # Adaptive learning rate
        if reward_trend < 0:
            for param_group in self.optimizer.param_groups:
                param_group["lr"] *= 0.9
            evolution_record["changes"].append("lr_decreased")
        elif reward_trend > 0.05:
            for param_group in self.optimizer.param_groups:
                param_group["lr"] = min(param_group["lr"] * 1.05, 1e-3)
            evolution_record["changes"].append("lr_increased")

        # Adjust reward weights if reasoning scores are low
        if avg_reward < 0.4:
            self.reasoning_weight = min(self.reasoning_weight + 0.05, 0.9)
            self.correctness_weight = 1.0 - self.reasoning_weight
            evolution_record["changes"].append("reasoning_weight_increased")

        self.evolution_history.append(evolution_record)
        logger.info(f"R-Zero evolution: {evolution_record['changes']}")

        return {"evolved": True, "record": evolution_record}

    def save_checkpoint(self, path: str):
        torch.save(
            {
                "model_state": self.reasoning_network.state_dict(),
                "optimizer_state": self.optimizer.state_dict(),
                "iteration": self.iteration,
                "reasoning_weight": self.reasoning_weight,
                "correctness_weight": self.correctness_weight,
                "evolution_history": self.evolution_history,
            },
            path,
        )

    def load_checkpoint(self, path: str):
        checkpoint = torch.load(path, map_location=self.device)
        self.reasoning_network.load_state_dict(checkpoint["model_state"])
        self.optimizer.load_state_dict(checkpoint["optimizer_state"])
        self.iteration = checkpoint["iteration"]
        self.reasoning_weight = checkpoint["reasoning_weight"]
        self.correctness_weight = checkpoint["correctness_weight"]
        self.evolution_history = checkpoint.get("evolution_history", [])
