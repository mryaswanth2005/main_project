"""
R-Zero Reasoning Engine
========================

Provides the core reasoning primitives used by both Challenger and Solver agents.
Implements chain-of-thought, tree-of-thought, and meta-cognitive reasoning patterns.
"""
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
import logging

logger = logging.getLogger(__name__)


@dataclass
class ThoughtNode:
    """A node in the reasoning tree."""
    id: int
    content: str
    logic_type: str
    confidence: float
    depth: int
    parent_id: Optional[int] = None
    children_ids: List[int] = field(default_factory=list)
    is_terminal: bool = False
    evaluation_score: float = 0.0


class ReasoningEngine:
    """
    Multi-strategy reasoning engine supporting:
    1. Chain-of-Thought (CoT): Linear sequential reasoning
    2. Tree-of-Thought (ToT): Branching exploration with backtracking
    3. Meta-Cognitive Reasoning: Self-reflection and strategy selection
    4. Analogical Transfer: Cross-domain reasoning patterns
    """

    LOGIC_TYPES = ["deductive", "inductive", "abductive", "analogical", "spatial"]

    def __init__(self, max_depth: int = 10, branching_factor: int = 3):
        self.max_depth = max_depth
        self.branching_factor = branching_factor
        self.node_counter = 0
        self.reasoning_patterns: Dict[str, List[str]] = {
            "mathematics": ["deductive", "inductive", "spatial"],
            "logic": ["deductive", "abductive", "inductive"],
            "science": ["inductive", "deductive", "abductive"],
            "language": ["analogical", "inductive", "deductive"],
            "critical_thinking": ["abductive", "deductive", "analogical"],
            "abstract_reasoning": ["analogical", "spatial", "deductive"],
        }

    def chain_of_thought(
        self,
        problem: str,
        domain: str = "logic",
        difficulty: float = 0.5,
    ) -> List[ThoughtNode]:
        """
        Generate a linear chain-of-thought reasoning trace.
        Steps build sequentially on each other.
        """
        preferred_types = self.reasoning_patterns.get(
            domain, ["deductive", "inductive"]
        )
        num_steps = max(2, int(difficulty * self.max_depth))
        chain = []

        for i in range(num_steps):
            self.node_counter += 1
            logic_type = preferred_types[i % len(preferred_types)]
            confidence = 0.5 + (i / num_steps) * 0.4 * np.random.uniform(0.8, 1.2)
            confidence = np.clip(confidence, 0.1, 0.99)

            node = ThoughtNode(
                id=self.node_counter,
                content=f"Step {i + 1}: Apply {logic_type} reasoning to {'initial problem' if i == 0 else 'previous conclusion'}",
                logic_type=logic_type,
                confidence=confidence,
                depth=i + 1,
                parent_id=chain[-1].id if chain else None,
                is_terminal=(i == num_steps - 1),
            )
            chain.append(node)

        return chain

    def tree_of_thought(
        self,
        problem: str,
        domain: str = "logic",
        difficulty: float = 0.5,
    ) -> Tuple[List[ThoughtNode], List[int]]:
        """
        Generate a tree-of-thought reasoning trace with branching and backtracking.
        Returns all nodes and the selected (best) path.

        The tree explores multiple approaches and selects the most promising branch.
        """
        preferred_types = self.reasoning_patterns.get(domain, ["deductive"])
        max_depth = max(3, int(difficulty * self.max_depth))
        all_nodes: List[ThoughtNode] = []

        # Root node
        self.node_counter += 1
        root = ThoughtNode(
            id=self.node_counter,
            content="Analyze the problem structure and identify key elements",
            logic_type=preferred_types[0],
            confidence=0.5,
            depth=0,
        )
        all_nodes.append(root)

        # BFS-like expansion with pruning
        frontier = [root]
        for depth in range(1, max_depth):
            new_frontier = []
            branches = min(self.branching_factor, max(1, int(difficulty * 3)))

            for parent in frontier:
                for b in range(branches):
                    self.node_counter += 1
                    logic_idx = (depth + b) % len(preferred_types)
                    confidence = (
                        parent.confidence
                        + np.random.uniform(-0.1, 0.15)
                    )
                    confidence = np.clip(confidence, 0.1, 0.99)

                    child = ThoughtNode(
                        id=self.node_counter,
                        content=f"Branch {b + 1} at depth {depth}: "
                        f"Apply {preferred_types[logic_idx]} reasoning",
                        logic_type=preferred_types[logic_idx],
                        confidence=confidence,
                        depth=depth,
                        parent_id=parent.id,
                        is_terminal=(depth == max_depth - 1),
                    )

                    parent.children_ids.append(child.id)
                    all_nodes.append(child)
                    new_frontier.append(child)

            # Prune: keep top candidates by confidence
            new_frontier.sort(key=lambda n: n.confidence, reverse=True)
            frontier = new_frontier[: self.branching_factor]

        # Find best path (highest cumulative confidence)
        best_leaf = max(
            [n for n in all_nodes if n.is_terminal],
            key=lambda n: n.confidence,
            default=root,
        )

        # Trace back best path
        best_path = []
        current = best_leaf
        node_map = {n.id: n for n in all_nodes}
        while current:
            best_path.append(current.id)
            current = node_map.get(current.parent_id)
        best_path.reverse()

        return all_nodes, best_path

    def meta_cognitive_reflection(
        self,
        reasoning_chain: List[ThoughtNode],
        problem_domain: str,
    ) -> Dict[str, Any]:
        """
        Perform meta-cognitive analysis on a reasoning chain.
        This is the 'thinking about thinking' component.
        """
        if not reasoning_chain:
            return {"quality": 0, "suggestions": ["No reasoning provided"]}

        # Analyze reasoning type distribution
        type_counts = {}
        for node in reasoning_chain:
            type_counts[node.logic_type] = type_counts.get(node.logic_type, 0) + 1

        total = sum(type_counts.values())
        type_distribution = {k: v / total for k, v in type_counts.items()}

        # Check for monotonic confidence (should generally increase)
        confidences = [n.confidence for n in reasoning_chain]
        confidence_trend = np.polyfit(range(len(confidences)), confidences, 1)[0]

        # Identify potential weaknesses
        suggestions = []

        preferred = set(self.reasoning_patterns.get(problem_domain, []))
        used = set(type_counts.keys())
        missing = preferred - used
        if missing:
            suggestions.append(
                f"Consider using {', '.join(missing)} reasoning for this domain"
            )

        if confidence_trend < -0.05:
            suggestions.append(
                "Confidence is declining — reconsider earlier assumptions"
            )

        if len(reasoning_chain) < 3:
            suggestions.append(
                "Reasoning chain is shallow — explore the problem more deeply"
            )

        depth_score = min(len(reasoning_chain) / self.max_depth, 1.0)
        diversity_score = len(used) / len(self.LOGIC_TYPES)
        confidence_score = np.mean(confidences)

        quality = (0.4 * depth_score + 0.3 * diversity_score + 0.3 * confidence_score)

        return {
            "quality": quality,
            "depth_score": depth_score,
            "diversity_score": diversity_score,
            "confidence_trend": confidence_trend,
            "type_distribution": type_distribution,
            "suggestions": suggestions,
            "strengths": self._identify_strengths(reasoning_chain),
        }

    def _identify_strengths(self, chain: List[ThoughtNode]) -> List[str]:
        """Identify reasoning strengths from the chain."""
        strengths = []
        if len(chain) >= 5:
            strengths.append("Deep analytical thinking")
        if any(n.logic_type == "analogical" for n in chain):
            strengths.append("Cross-domain thinking")
        if any(n.logic_type == "abductive" for n in chain):
            strengths.append("Hypothesis-driven reasoning")

        confidences = [n.confidence for n in chain]
        if confidences and confidences[-1] > 0.8:
            strengths.append("Strong conclusion confidence")

        return strengths if strengths else ["Foundational reasoning present"]

    def evaluate_student_reasoning(
        self,
        student_steps: List[Dict[str, Any]],
        reference_chain: List[ThoughtNode],
        difficulty: float,
    ) -> Dict[str, float]:
        """
        Evaluate student reasoning against a reference chain.
        Does NOT require exact match — evaluates reasoning structure.
        """
        if not student_steps:
            return {
                "reasoning_depth_score": 0.0,
                "reasoning_quality_score": 0.0,
                "creativity_score": 0.0,
                "efficiency_score": 0.0,
            }

        # Depth comparison
        expected_depth = len(reference_chain)
        actual_depth = len(student_steps)
        depth_score = min(actual_depth / max(expected_depth, 1), 1.0)

        # Logic type coverage
        ref_types = set(n.logic_type for n in reference_chain)
        student_types = set(s.get("logic_type", "") for s in student_steps)
        coverage = len(ref_types & student_types) / max(len(ref_types), 1)

        # Quality: are steps logically coherent?
        quality_scores = []
        for i in range(1, len(student_steps)):
            curr = student_steps[i]
            prev = student_steps[i - 1]
            # Simple heuristic: steps that reference previous work
            has_reference = any(
                word in curr.get("description", "").lower()
                for word in ["therefore", "because", "since", "from step", "building on"]
            )
            quality_scores.append(0.8 if has_reference else 0.4)

        quality_score = np.mean(quality_scores) if quality_scores else 0.3

        # Creativity: novel approaches not in reference
        novel_types = student_types - ref_types
        creativity_score = min(len(novel_types) * 0.3 + 0.2, 1.0)

        # Efficiency: appropriate number of steps for difficulty
        expected_steps = max(2, int(difficulty * 10))
        ratio = actual_depth / expected_steps
        if 0.5 <= ratio <= 1.5:
            efficiency_score = 1.0
        elif ratio < 0.5:
            efficiency_score = ratio * 2
        else:
            efficiency_score = max(0.2, 1.0 - (ratio - 1.5) * 0.3)

        return {
            "reasoning_depth_score": depth_score,
            "reasoning_quality_score": quality_score,
            "creativity_score": creativity_score,
            "efficiency_score": efficiency_score,
            "coverage_score": coverage,
        }
