"""
Diagnostic Service
===================

Administers the initial diagnostic test to assess student level.
Generates a calibrated set of questions across domains and difficulty
levels to establish baseline cognitive profile.
"""
import numpy as np
from typing import Dict, List, Any
from datetime import datetime
import logging

from database.models import StudentLevel

logger = logging.getLogger(__name__)


# ── Diagnostic Question Bank ─────────────────────────────
# Multi-domain, multi-difficulty questions for initial assessment.
# Each tests different cognitive skills.

DIAGNOSTIC_QUESTIONS = [
    # BEGINNER (difficulty 0.1-0.3)
    {
        "id": 1,
        "domain": "logic",
        "difficulty": 0.15,
        "problem": "If all cats are animals, and Whiskers is a cat, what can you conclude about Whiskers?",
        "options": [
            "Whiskers is an animal",
            "All animals are cats",
            "Whiskers might not be an animal",
            "Not enough information",
        ],
        "correct": 0,
        "reasoning_type": "deductive",
        "cognitive_skill": "logical",
    },
    {
        "id": 2,
        "domain": "mathematics",
        "difficulty": 0.2,
        "problem": "What is the next number in the sequence: 2, 4, 6, 8, ___?",
        "options": ["9", "10", "12", "16"],
        "correct": 1,
        "reasoning_type": "inductive",
        "cognitive_skill": "analytical",
    },
    {
        "id": 3,
        "domain": "critical_thinking",
        "difficulty": 0.25,
        "problem": "A store sells apples for $1 each. If you buy 3, you get 1 free. What is the cost per apple when buying 3?",
        "options": ["$1.00", "$0.75", "$0.80", "$0.67"],
        "correct": 1,
        "reasoning_type": "deductive",
        "cognitive_skill": "analytical",
    },
    # ELEMENTARY (difficulty 0.3-0.5)
    {
        "id": 4,
        "domain": "logic",
        "difficulty": 0.4,
        "problem": "If some dogs are brown, and Rover is a dog, which statement MUST be true?",
        "options": [
            "Rover is brown",
            "Rover might or might not be brown",
            "Rover is not brown",
            "All dogs are brown",
        ],
        "correct": 1,
        "reasoning_type": "deductive",
        "cognitive_skill": "logical",
    },
    {
        "id": 5,
        "domain": "abstract_reasoning",
        "difficulty": 0.4,
        "problem": "Pen is to Writing as Brush is to ___?",
        "options": ["Paper", "Painting", "Color", "Artist"],
        "correct": 1,
        "reasoning_type": "analogical",
        "cognitive_skill": "abstract",
    },
    {
        "id": 6,
        "domain": "science",
        "difficulty": 0.45,
        "problem": "An ice cube is left on a table. After 2 hours, there's a puddle of water. What is the BEST explanation?",
        "options": [
            "Water appeared from nowhere",
            "The ice changed state from solid to liquid due to heat absorption",
            "Someone spilled water",
            "The table produced water",
        ],
        "correct": 1,
        "reasoning_type": "abductive",
        "cognitive_skill": "analytical",
    },
    # INTERMEDIATE (difficulty 0.5-0.7)
    {
        "id": 7,
        "domain": "mathematics",
        "difficulty": 0.55,
        "problem": "A number when multiplied by 3 and then increased by 7 gives 28. What is the number?",
        "options": ["5", "7", "8", "9"],
        "correct": 1,
        "reasoning_type": "deductive",
        "cognitive_skill": "analytical",
    },
    {
        "id": 8,
        "domain": "logic",
        "difficulty": 0.6,
        "problem": "None of the plants in the garden are roses. Some of the plants in the garden are flowering. What can we conclude?",
        "options": [
            "No roses are flowering",
            "Some flowering plants are not roses",
            "All flowering plants are roses",
            "No conclusion possible",
        ],
        "correct": 1,
        "reasoning_type": "deductive",
        "cognitive_skill": "logical",
    },
    {
        "id": 9,
        "domain": "critical_thinking",
        "difficulty": 0.65,
        "problem": "'Studies show that people who eat breakfast score higher on tests. Therefore, eating breakfast makes you smarter.' What is the logical flaw?",
        "options": [
            "The statement is completely correct",
            "Correlation does not imply causation",
            "The sample size is too small",
            "Breakfast is unhealthy",
        ],
        "correct": 1,
        "reasoning_type": "abductive",
        "cognitive_skill": "analytical",
    },
    # ADVANCED (difficulty 0.7-0.85)
    {
        "id": 10,
        "domain": "abstract_reasoning",
        "difficulty": 0.75,
        "problem": "If: □ → ○ → △ and ○ → △ → ◇, then □ → ○ → ? → ?",
        "options": ["△ → ◇", "○ → □", "◇ → △", "□ → ○"],
        "correct": 0,
        "reasoning_type": "deductive",
        "cognitive_skill": "spatial",
    },
    {
        "id": 11,
        "domain": "logic",
        "difficulty": 0.8,
        "problem": "In a room of 30 people, what is the MINIMUM number of people who must share a birth month? Use the Pigeonhole principle.",
        "options": ["2", "3", "4", "5"],
        "correct": 1,
        "reasoning_type": "deductive",
        "cognitive_skill": "logical",
    },
    {
        "id": 12,
        "domain": "science",
        "difficulty": 0.8,
        "problem": "The half-life of a radioactive substance is 10 years. If you start with 100g, approximately how much remains after 30 years?",
        "options": ["33.3g", "25g", "12.5g", "10g"],
        "correct": 2,
        "reasoning_type": "deductive",
        "cognitive_skill": "analytical",
    },
]


class DiagnosticService:
    """
    Administers and evaluates the initial diagnostic assessment.
    Uses adaptive testing: if early questions are answered correctly,
    skip to harder ones.
    """

    def get_diagnostic_questions(self) -> List[Dict[str, Any]]:
        """Get the full set of diagnostic questions."""
        return [
            {
                "question_id": q["id"],
                "domain": q["domain"],
                "difficulty": q["difficulty"],
                "problem_statement": q["problem"],
                "options": q.get("options"),
                "requires_reasoning": True,
            }
            for q in DIAGNOSTIC_QUESTIONS
        ]

    def evaluate_diagnostic(
        self,
        answers: List[Dict[str, Any]],
        total_time: float,
    ) -> Dict[str, Any]:
        """
        Evaluate diagnostic answers and determine student level.

        Args:
            answers: List of {"question_id": int, "answer": str/int, "reasoning": str}
            total_time: Total time spent in seconds

        Returns:
            Level assignment, cognitive profile, and recommendations
        """
        question_map = {q["id"]: q for q in DIAGNOSTIC_QUESTIONS}

        # Score each answer
        scores_by_difficulty = []
        scores_by_domain = {}
        scores_by_skill = {}
        reasoning_quality = []

        for answer in answers:
            qid = answer.get("question_id")
            question = question_map.get(qid)
            if not question:
                continue

            # Check correctness
            student_answer = answer.get("answer")
            if isinstance(student_answer, int):
                is_correct = student_answer == question["correct"]
            else:
                is_correct = str(student_answer) == str(question["correct"])

            # Score reasoning quality (basic heuristic)
            reasoning = answer.get("reasoning", "")
            reasoning_score = self._score_reasoning(reasoning)
            reasoning_quality.append(reasoning_score)

            # Weighted score: correctness + reasoning
            score = 0.6 * (1.0 if is_correct else 0.0) + 0.4 * reasoning_score

            scores_by_difficulty.append(
                (question["difficulty"], score)
            )

            # Domain aggregation
            domain = question["domain"]
            if domain not in scores_by_domain:
                scores_by_domain[domain] = []
            scores_by_domain[domain].append(score)

            # Cognitive skill aggregation
            skill = question["cognitive_skill"]
            if skill not in scores_by_skill:
                scores_by_skill[skill] = []
            scores_by_skill[skill].append(score)

        # Determine level using IRT-like ability estimation
        ability = self._estimate_ability(scores_by_difficulty)
        level = self._ability_to_level(ability)
        level_score = self._ability_to_level_score(ability, level)

        # Build cognitive profile
        cognitive_profile = {
            skill: np.mean(scores) for skill, scores in scores_by_skill.items()
        }
        # Fill missing skills with default
        for skill in ["logical", "spatial", "verbal", "abstract", "analytical", "creative"]:
            if skill not in cognitive_profile:
                cognitive_profile[skill] = 0.5

        # Identify strengths and weaknesses
        sorted_skills = sorted(
            cognitive_profile.items(), key=lambda x: x[1], reverse=True
        )
        strengths = [s[0] for s in sorted_skills[:2]]
        weaknesses = [s[0] for s in sorted_skills[-2:]]

        # Recommend domains based on weaknesses
        skill_to_domain = {
            "logical": "logic",
            "analytical": "mathematics",
            "abstract": "abstract_reasoning",
            "verbal": "critical_thinking",
            "spatial": "abstract_reasoning",
            "creative": "science",
        }
        recommended = list(set(
            skill_to_domain.get(w, "logic") for w in weaknesses
        ))

        # Reasoning baseline
        reasoning_baseline = np.mean(reasoning_quality) if reasoning_quality else 0.3

        result = {
            "assigned_level": level,
            "level_score": level_score,
            "cognitive_profile": cognitive_profile,
            "strengths": strengths,
            "weaknesses": weaknesses,
            "recommended_domains": recommended,
            "reasoning_baseline": reasoning_baseline,
            "estimated_ability": ability,
            "time_per_question": total_time / max(len(answers), 1),
            "total_questions": len(answers),
        }

        logger.info(
            f"Diagnostic result: level={level}, ability={ability:.3f}, "
            f"score={level_score:.1f}"
        )

        return result

    def _score_reasoning(self, reasoning: str) -> float:
        """Score the quality of written reasoning (basic heuristic)."""
        if not reasoning or len(reasoning.strip()) < 5:
            return 0.1

        score = 0.2  # base for attempting

        # Length (more explanation generally = more reasoning)
        words = reasoning.split()
        if len(words) >= 10:
            score += 0.2
        if len(words) >= 25:
            score += 0.1

        # Logical connectors
        connectors = [
            "because", "therefore", "since", "if", "then",
            "so", "thus", "hence", "implies", "conclude",
        ]
        connector_count = sum(
            1 for w in words if w.lower() in connectors
        )
        score += min(connector_count * 0.1, 0.3)

        # Step-by-step indicators
        step_indicators = ["first", "second", "then", "next", "finally", "step"]
        step_count = sum(
            1 for w in words if w.lower() in step_indicators
        )
        score += min(step_count * 0.1, 0.2)

        return min(score, 1.0)

    def _estimate_ability(
        self, scores_by_difficulty: List[tuple]
    ) -> float:
        """
        Estimate ability using weighted scoring.
        Correct answers on harder questions indicate higher ability.
        """
        if not scores_by_difficulty:
            return 0.3

        # Weight by difficulty level
        total_weight = 0
        weighted_score = 0
        for difficulty, score in scores_by_difficulty:
            weight = 0.5 + difficulty  # harder questions count more
            weighted_score += score * weight
            total_weight += weight

        return weighted_score / max(total_weight, 1e-10)

    def _ability_to_level(self, ability: float) -> str:
        """Map ability estimate to student level."""
        if ability >= 0.75:
            return "advanced"
        elif ability >= 0.55:
            return "intermediate"
        elif ability >= 0.35:
            return "elementary"
        else:
            return "beginner"

    def _ability_to_level_score(self, ability: float, level: str) -> float:
        """Compute score within the assigned level (0-100)."""
        level_ranges = {
            "beginner": (0.0, 0.35),
            "elementary": (0.35, 0.55),
            "intermediate": (0.55, 0.75),
            "advanced": (0.75, 0.90),
            "expert": (0.90, 1.0),
        }
        low, high = level_ranges.get(level, (0, 1))
        within_range = (ability - low) / max(high - low, 0.01)
        return np.clip(within_range * 100, 0, 100)
