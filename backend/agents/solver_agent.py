"""
Solver Agent
=============

Performs multi-step reasoning evaluation, analyzes student solutions,
and provides meta-cognitive feedback. The Solver doesn't just check
answers — it evaluates the QUALITY of reasoning.

Core responsibilities:
1. Evaluate student reasoning traces (not just final answers)
2. Score reasoning depth, coherence, creativity, and efficiency
3. Generate meta-cognitive feedback for learning improvement
4. Provide step-by-step analysis of where reasoning went right/wrong
5. Self-improve evaluation accuracy through R-Zero framework
"""
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import logging

from agents.r_zero.framework import RZeroFramework, ReasoningTrace
from agents.r_zero.reasoning_engine import ReasoningEngine, ThoughtNode
from agents.r_zero.reward_model import RewardModel, RewardSignal

logger = logging.getLogger(__name__)


class SolverAgent:
    """
    Solver Agent: Multi-step reasoning evaluator with meta-cognitive feedback.

    Evaluation Philosophy:
    - Correctness is necessary but not sufficient
    - Reasoning quality matters more than the final answer
    - Students who show good reasoning with wrong answers learn more
      than students who guess correctly
    - Feedback should be constructive and specific
    """

    def __init__(self, r_zero: Optional[RZeroFramework] = None):
        self.r_zero = r_zero or RZeroFramework()
        self.reasoning_engine = ReasoningEngine()
        self.reward_model = RewardModel()
        self.version = "1.0.0"
        self.evaluations_performed = 0

        # Scoring weights (reasoning-first)
        self.weights = {
            "correctness": 0.25,
            "reasoning_depth": 0.30,
            "reasoning_quality": 0.20,
            "creativity": 0.15,
            "efficiency": 0.10,
        }

    def evaluate_submission(
        self,
        task: Dict[str, Any],
        student_answer: str,
        student_reasoning_steps: List[Dict[str, Any]],
        time_spent_seconds: float,
    ) -> Dict[str, Any]:
        """
        Comprehensive evaluation of a student's task submission.

        Args:
            task: The original task definition
            student_answer: Student's final answer
            student_reasoning_steps: List of reasoning steps provided
            time_spent_seconds: Time taken to complete

        Returns:
            Complete evaluation with scores, feedback, and progression data
        """
        self.evaluations_performed += 1

        # 1. Generate reference reasoning for comparison
        reference_chain = self.reasoning_engine.chain_of_thought(
            task.get("problem_statement", ""),
            task.get("domain", "logic"),
            task.get("difficulty", 0.5),
        )

        # 2. Evaluate correctness
        correctness_result = self._evaluate_correctness(
            student_answer, task.get("reference_solution", ""), task
        )

        # 3. Evaluate reasoning structure
        reasoning_scores = self.reasoning_engine.evaluate_student_reasoning(
            student_reasoning_steps, reference_chain, task.get("difficulty", 0.5)
        )

        # 4. Compute reward signal using R-Zero reward model
        reward_signal = self.reward_model.compute_total_reward(
            steps=student_reasoning_steps,
            is_correct=correctness_result["is_correct"],
            partial_score=correctness_result["partial_score"],
            task_difficulty=task.get("difficulty", 0.5),
            max_expected_depth=task.get("reasoning_steps_expected", 5),
        )

        # 5. Meta-cognitive analysis
        meta_analysis = self.reasoning_engine.meta_cognitive_reflection(
            [
                ThoughtNode(
                    id=i + 1,
                    content=s.get("description", ""),
                    logic_type=s.get("logic_type", "deductive"),
                    confidence=s.get("confidence", 0.5),
                    depth=i + 1,
                    parent_id=i if i > 0 else None,
                )
                for i, s in enumerate(student_reasoning_steps)
            ],
            task.get("domain", "logic"),
        )

        # 6. Compute final scores
        scores = self._compute_final_scores(
            correctness_result, reasoning_scores, reward_signal, time_spent_seconds, task
        )

        # 7. Generate feedback
        feedback = self._generate_feedback(
            scores, meta_analysis, correctness_result, reasoning_scores, task
        )

        evaluation = {
            "is_correct": correctness_result["is_correct"],
            "correctness_score": scores["correctness"],
            "reasoning_depth_score": scores["reasoning_depth"],
            "reasoning_quality_score": scores["reasoning_quality"],
            "creativity_score": scores["creativity"],
            "efficiency_score": scores["efficiency"],
            "overall_score": scores["overall"],
            "feedback": feedback,
            "reward_signal": reward_signal.to_dict(),
            "meta_analysis": meta_analysis,
            "time_analysis": self._analyze_time(time_spent_seconds, task),
        }

        logger.info(
            f"Solver evaluation: overall={scores['overall']:.3f}, "
            f"correct={correctness_result['is_correct']}, "
            f"reasoning_depth={scores['reasoning_depth']:.3f}"
        )

        return evaluation

    def _evaluate_correctness(
        self, student_answer: str, reference_solution: str, task: Dict
    ) -> Dict[str, Any]:
        """
        Evaluate answer correctness with partial credit.
        Uses semantic similarity rather than exact matching.
        """
        if not student_answer or not reference_solution:
            return {
                "is_correct": False,
                "partial_score": 0.1,  # minimum for attempting
                "analysis": "Unable to fully evaluate without reference",
            }

        student_lower = student_answer.lower().strip()
        reference_lower = reference_solution.lower().strip()

        # Exact match
        if student_lower == reference_lower:
            return {"is_correct": True, "partial_score": 1.0, "analysis": "Exact match"}

        # Containment check (answer within response)
        if reference_lower in student_lower or student_lower in reference_lower:
            return {
                "is_correct": True,
                "partial_score": 0.9,
                "analysis": "Answer contained in response",
            }

        # Numeric comparison (for math problems)
        try:
            student_num = float(
                "".join(c for c in student_answer if c.isdigit() or c in ".-")
            )
            ref_num = float(
                "".join(c for c in reference_solution if c.isdigit() or c in ".-")
            )
            if abs(student_num - ref_num) < 0.01 * abs(ref_num + 1e-10):
                return {
                    "is_correct": True,
                    "partial_score": 1.0,
                    "analysis": "Numerically correct",
                }
            elif abs(student_num - ref_num) < 0.1 * abs(ref_num + 1e-10):
                return {
                    "is_correct": False,
                    "partial_score": 0.7,
                    "analysis": "Close to correct answer",
                }
        except (ValueError, ZeroDivisionError):
            pass

        # Keyword overlap
        student_words = set(student_lower.split())
        ref_words = set(reference_lower.split())
        if ref_words:
            overlap = len(student_words & ref_words) / len(ref_words)
            return {
                "is_correct": overlap > 0.7,
                "partial_score": min(overlap + 0.1, 1.0),
                "analysis": f"Keyword overlap: {overlap:.2f}",
            }

        return {
            "is_correct": False,
            "partial_score": 0.1,
            "analysis": "No match found",
        }

    def _compute_final_scores(
        self,
        correctness: Dict,
        reasoning_scores: Dict[str, float],
        reward_signal: RewardSignal,
        time_spent: float,
        task: Dict,
    ) -> Dict[str, float]:
        """Compute weighted final scores."""
        scores = {
            "correctness": correctness["partial_score"],
            "reasoning_depth": reasoning_scores.get("reasoning_depth_score", 0),
            "reasoning_quality": reasoning_scores.get("reasoning_quality_score", 0),
            "creativity": reasoning_scores.get("creativity_score", 0),
            "efficiency": reasoning_scores.get("efficiency_score", 0),
        }

        # Blend with R-Zero reward signal
        scores["reasoning_depth"] = (
            0.6 * scores["reasoning_depth"] + 0.4 * reward_signal.depth_reward
        )
        scores["reasoning_quality"] = (
            0.6 * scores["reasoning_quality"] + 0.4 * reward_signal.coherence_reward
        )

        # Compute overall weighted score
        scores["overall"] = sum(
            self.weights[k] * scores[k] for k in self.weights
        )

        return scores

    def _analyze_time(
        self, time_spent: float, task: Dict
    ) -> Dict[str, Any]:
        """Analyze time spent relative to expected effort."""
        difficulty = task.get("difficulty", 0.5)
        expected_time = 60 + difficulty * 300  # 1 min to 6 min

        ratio = time_spent / max(expected_time, 1)

        if ratio < 0.3:
            assessment = "Very quick — may indicate guessing or high mastery"
        elif ratio < 0.7:
            assessment = "Efficient — good problem-solving speed"
        elif ratio < 1.3:
            assessment = "Appropriate time investment"
        elif ratio < 2.0:
            assessment = "Extended effort — may indicate productive struggle"
        else:
            assessment = "Significant time invested — consider if approach needs revision"

        return {
            "time_spent_seconds": time_spent,
            "expected_time_seconds": expected_time,
            "ratio": ratio,
            "assessment": assessment,
        }

    def _generate_feedback(
        self,
        scores: Dict[str, float],
        meta_analysis: Dict,
        correctness: Dict,
        reasoning_scores: Dict,
        task: Dict,
    ) -> Dict[str, Any]:
        """
        Generate comprehensive meta-cognitive feedback.
        This is what makes the system educational, not just evaluative.
        """
        strengths = []
        weaknesses = []
        growth_areas = []
        next_steps = []

        # Analyze each dimension
        if scores["correctness"] >= 0.8:
            strengths.append("Strong grasp of the core concept")
        elif scores["correctness"] >= 0.5:
            growth_areas.append("Understanding is developing — review the fundamental principles")
        else:
            weaknesses.append("The final answer needs revision — focus on the core logic")

        if scores["reasoning_depth"] >= 0.7:
            strengths.append("Excellent reasoning depth — showing thorough analysis")
        elif scores["reasoning_depth"] >= 0.4:
            growth_areas.append("Try to explore the problem more deeply before concluding")
        else:
            weaknesses.append("Reasoning is too shallow — break the problem into more steps")
            next_steps.append(
                f"Aim for at least {task.get('reasoning_steps_expected', 3)} reasoning steps"
            )

        if scores["reasoning_quality"] >= 0.7:
            strengths.append("Logical coherence between steps is strong")
        else:
            weaknesses.append("Some reasoning steps don't logically follow from previous ones")
            next_steps.append("Use linking words like 'therefore', 'because', 'since' to connect steps")

        if scores["creativity"] >= 0.6:
            strengths.append("Creative approach — exploring multiple reasoning types")
        else:
            growth_areas.append("Try applying different reasoning approaches (analogical, abductive)")

        if scores["efficiency"] >= 0.7:
            strengths.append("Efficient problem-solving approach")
        elif scores["efficiency"] < 0.4:
            growth_areas.append("Solution approach could be more focused")

        # Add meta-analysis suggestions
        if meta_analysis.get("suggestions"):
            next_steps.extend(meta_analysis["suggestions"][:2])

        # Add meta-analysis strengths
        if meta_analysis.get("strengths"):
            strengths.extend(meta_analysis["strengths"])

        # Level-appropriate encouragement
        overall = scores["overall"]
        if overall >= 0.8:
            summary = "Outstanding work! Your reasoning shows real depth and sophistication."
        elif overall >= 0.6:
            summary = "Good progress. Your reasoning is developing well — focus on the growth areas below."
        elif overall >= 0.4:
            summary = "Solid attempt. The key to improvement is deepening your reasoning process."
        else:
            summary = "Every attempt builds understanding. Focus on breaking the problem into smaller, clearer steps."

        return {
            "summary": summary,
            "overall_score": overall,
            "strengths": list(set(strengths)),
            "weaknesses": list(set(weaknesses)),
            "growth_areas": list(set(growth_areas)),
            "next_steps": list(set(next_steps)),
            "reasoning_type_analysis": meta_analysis.get("type_distribution", {}),
        }

    def reason_for_self_play(
        self, task: Dict[str, Any]
    ) -> Tuple[Dict, str, float]:
        """
        Generate a reasoning attempt for self-play (Solver vs Challenger).
        Returns: (trace_dict, answer, confidence)
        """
        # Use R-Zero to generate reasoning trace
        r_zero_trace = self.r_zero.generate_reasoning_trace(task)

        # Also generate via reasoning engine
        chain = self.reasoning_engine.chain_of_thought(
            task.get("problem_statement", ""),
            task.get("domain", "logic"),
            task.get("difficulty", 0.5),
        )

        # Combine into trace dict
        trace = {
            "steps": [
                {
                    "step": n.id,
                    "description": n.content,
                    "logic_type": n.logic_type,
                    "confidence": n.confidence,
                }
                for n in chain
            ],
            "r_zero_depth": r_zero_trace.total_depth,
            "r_zero_confidence": r_zero_trace.final_confidence,
        }

        answer = f"Solved with {len(chain)} reasoning steps"
        confidence = r_zero_trace.final_confidence

        return trace, answer, confidence

    def compute_self_play_rewards(
        self, trace: Dict, task: Dict
    ) -> Tuple[float, float]:
        """
        Compute rewards for both solver and challenger in self-play.
        
        Returns: (solver_reward, challenger_reward)
        """
        steps = trace.get("steps", [])
        confidence = trace.get("r_zero_confidence", 0.5)

        # Solver reward: quality of reasoning
        solver_signal = self.reward_model.compute_total_reward(
            steps=steps,
            is_correct=confidence > 0.6,
            partial_score=confidence,
            task_difficulty=task.get("difficulty", 0.5),
        )
        solver_reward = solver_signal.total

        # Challenger reward: inversely related to solver success
        # Good challenger creates tasks that are challenging but solvable
        if 0.3 < solver_reward < 0.7:
            # Sweet spot: task is challenging but not impossible
            challenger_reward = 0.8
        elif solver_reward >= 0.7:
            # Task too easy
            challenger_reward = 0.3
        else:
            # Task too hard
            challenger_reward = 0.4

        return solver_reward, challenger_reward

    def get_stats(self) -> Dict[str, Any]:
        return {
            "version": self.version,
            "evaluations_performed": self.evaluations_performed,
            "scoring_weights": self.weights,
        }
