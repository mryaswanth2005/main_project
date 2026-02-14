"""
Challenger Agent
=================

Autonomous agent that generates adaptive learning tasks.
Uses the R-Zero framework to create tasks that target specific
cognitive skills at the appropriate difficulty level for each student.

The Challenger's goal is to create tasks that are:
1. At the edge of the student's ability (zone of proximal development)
2. Targeting identified weaknesses
3. Requiring genuine reasoning (not pattern matching)
4. Domain-appropriate and pedagogically sound
"""
import numpy as np
import uuid
from typing import Dict, List, Any, Optional
from datetime import datetime
import logging

from agents.r_zero.framework import RZeroFramework, ReasoningTrace
from agents.r_zero.reasoning_engine import ReasoningEngine

logger = logging.getLogger(__name__)


# ── Task Templates ────────────────────────────────────────
# These are structural templates, NOT content. Content is generated
# dynamically based on student profile and domain.

TASK_TEMPLATES = {
    "mathematics": {
        "pattern_recognition": {
            "template": "Identify the pattern in the following sequence and determine the next {count} terms: {sequence}. Explain the underlying rule governing this sequence.",
            "reasoning_types": ["inductive", "deductive"],
            "min_steps": 3,
        },
        "proof_construction": {
            "template": "Prove that {statement}. Show each logical step clearly.",
            "reasoning_types": ["deductive"],
            "min_steps": 4,
        },
        "optimization": {
            "template": "Given the constraints {constraints}, find the optimal solution for {objective}. Justify why your solution is optimal.",
            "reasoning_types": ["deductive", "abductive"],
            "min_steps": 5,
        },
        "word_problem": {
            "template": "{scenario}. Determine {question}. Show your reasoning step by step.",
            "reasoning_types": ["deductive", "inductive"],
            "min_steps": 3,
        },
    },
    "logic": {
        "syllogism": {
            "template": "Given the premises: {premises}. What can be logically concluded? Identify any fallacies in the following argument: {argument}.",
            "reasoning_types": ["deductive"],
            "min_steps": 3,
        },
        "truth_table": {
            "template": "Determine whether the following statement is a tautology, contradiction, or contingency: {expression}. Prove your answer.",
            "reasoning_types": ["deductive"],
            "min_steps": 4,
        },
        "puzzle": {
            "template": "{puzzle_setup}. Using only the given clues, determine {question}.",
            "reasoning_types": ["deductive", "abductive"],
            "min_steps": 5,
        },
    },
    "science": {
        "hypothesis": {
            "template": "Given the following observations: {observations}. Formulate a hypothesis that explains all observations. What experiment would you propose to test it?",
            "reasoning_types": ["inductive", "abductive"],
            "min_steps": 4,
        },
        "cause_effect": {
            "template": "Analyze the following scenario: {scenario}. Identify the causal chain and predict what would happen if {change}.",
            "reasoning_types": ["deductive", "abductive"],
            "min_steps": 4,
        },
    },
    "critical_thinking": {
        "argument_analysis": {
            "template": "Evaluate the following argument: '{argument}'. Identify the premises, conclusion, and any logical fallacies. Rate the argument's strength.",
            "reasoning_types": ["deductive", "abductive"],
            "min_steps": 4,
        },
        "perspective_shift": {
            "template": "Consider the issue: {issue}. Present three fundamentally different perspectives, identify the assumptions each relies on, and evaluate which has the strongest logical foundation.",
            "reasoning_types": ["analogical", "abductive"],
            "min_steps": 5,
        },
    },
    "abstract_reasoning": {
        "analogy": {
            "template": "{A} is to {B} as {C} is to ___. Explain the relationship and provide your answer with justification.",
            "reasoning_types": ["analogical"],
            "min_steps": 3,
        },
        "pattern_matrix": {
            "template": "In the following {n}x{n} matrix of symbols, identify the rule governing rows and columns, then determine the missing element: {matrix}.",
            "reasoning_types": ["spatial", "inductive"],
            "min_steps": 4,
        },
    },
}

# Content generation pools
MATH_SEQUENCES = [
    ([2, 6, 18, 54], "geometric", "multiply by 3"),
    ([1, 1, 2, 3, 5, 8], "fibonacci", "sum of previous two"),
    ([1, 4, 9, 16, 25], "squares", "perfect squares"),
    ([2, 3, 5, 7, 11, 13], "primes", "prime numbers"),
    ([1, 3, 6, 10, 15], "triangular", "triangular numbers"),
    ([0, 1, 1, 2, 4, 7, 13], "tribonacci", "sum of previous three"),
    ([1, 2, 4, 8, 16], "powers_of_2", "powers of 2"),
    ([3, 7, 15, 31, 63], "mersenne", "2^n - 1"),
]

LOGIC_PUZZLES = [
    {
        "setup": "Three people (A, B, C) each wear a different colored hat (red, blue, green). A says 'I am not wearing red.' B says 'I am not wearing blue.' C says 'I am not wearing red.'",
        "question": "who wears which hat, given that exactly one person is lying",
        "difficulty": 0.5,
    },
    {
        "setup": "In a group of 5 friends, each likes exactly one sport. Alex likes neither football nor tennis. Beth likes basketball. Chris does not like cricket. Dana likes football. The fifth person likes the remaining sport.",
        "question": "which sport does each person like",
        "difficulty": 0.4,
    },
    {
        "setup": "Four houses in a row are painted different colors: red, blue, green, yellow. The red house is not next to the blue house. The green house is to the left of the yellow house. The blue house is between two other houses.",
        "question": "the order of the houses from left to right",
        "difficulty": 0.6,
    },
]

SCIENCE_SCENARIOS = [
    {
        "observations": "A plant grows faster near a window than in the center of the room. A plant covered with a dark cloth stops growing. A plant under green light grows slower than under white light.",
        "change": "the plant were placed under red light only",
        "difficulty": 0.4,
    },
    {
        "observations": "Metal A sinks in water but floats in mercury. Metal B floats in water. When equal volumes of A and B are combined, the mixture sinks in water.",
        "change": "the ratio of A to B were 1:3",
        "difficulty": 0.6,
    },
]


class ChallengerAgent:
    """
    Autonomous Challenger Agent that generates adaptive learning tasks.
    Evolves its task generation strategy through the R-Zero framework.
    """

    def __init__(self, r_zero: Optional[RZeroFramework] = None):
        self.r_zero = r_zero or RZeroFramework()
        self.reasoning_engine = ReasoningEngine()
        self.version = "1.0.0"
        self.tasks_generated = 0
        self.generation_history: List[Dict] = []

    def generate_task(
        self,
        student_profile: Dict[str, Any],
        target_difficulty: Optional[float] = None,
        target_domain: Optional[str] = None,
        focus_skills: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Generate an adaptive task tuned to the student's current level.

        Args:
            student_profile: Student's cognitive profile, level, and history
            target_difficulty: Override difficulty (0-1)
            target_domain: Specific domain to target
            focus_skills: Specific cognitive skills to exercise

        Returns:
            Complete task dictionary ready for the student
        """
        # Determine difficulty from student profile
        difficulty = target_difficulty or self._compute_target_difficulty(student_profile)

        # Select domain based on student weaknesses or preference
        domain = target_domain or self._select_domain(student_profile)

        # Select task type within domain
        task_type = self._select_task_type(domain, difficulty, focus_skills)

        # Generate task content
        task_content = self._generate_content(domain, task_type, difficulty)

        # Generate reference reasoning chain (used by Solver for evaluation)
        reference_chain = self.reasoning_engine.chain_of_thought(
            task_content["problem_statement"], domain, difficulty
        )

        # Build task
        task = {
            "id": str(uuid.uuid4()),
            "domain": domain,
            "difficulty": difficulty,
            "title": task_content["title"],
            "problem_statement": task_content["problem_statement"],
            "constraints": task_content.get("constraints", []),
            "hints": self._generate_hints(task_content, difficulty),
            "reference_solution": task_content.get("reference_solution", ""),
            "reasoning_steps_expected": len(reference_chain),
            "solution_paths_count": task_content.get("solution_paths", 1),
            "challenger_version": self.version,
            "generation_params": {
                "target_difficulty": difficulty,
                "student_level": student_profile.get("current_level", "beginner"),
                "focus_skills": focus_skills or [],
            },
            "target_cognitive_skills": task_content.get(
                "cognitive_skills",
                TASK_TEMPLATES.get(domain, {}).get(task_type, {}).get(
                    "reasoning_types", ["deductive"]
                ),
            ),
            "reference_chain": [
                {
                    "step": n.id,
                    "content": n.content,
                    "logic_type": n.logic_type,
                    "confidence": n.confidence,
                }
                for n in reference_chain
            ],
        }

        self.tasks_generated += 1
        self.generation_history.append(
            {
                "task_id": task["id"],
                "domain": domain,
                "difficulty": difficulty,
                "timestamp": datetime.utcnow().isoformat(),
            }
        )

        logger.info(
            f"Challenger generated task: domain={domain}, "
            f"difficulty={difficulty:.2f}, steps={len(reference_chain)}"
        )

        return task

    def _compute_target_difficulty(self, student_profile: Dict) -> float:
        """
        Compute optimal difficulty using zone of proximal development theory.
        Target: slightly above current comfort zone.
        """
        comfort_zone = student_profile.get("difficulty_comfort_zone", 0.3)
        velocity = student_profile.get("learning_velocity", 1.0)
        level_score = student_profile.get("level_score", 0.0) / 100.0

        # Base difficulty: comfort zone + stretch
        stretch = 0.10 * velocity
        target = comfort_zone + stretch

        # Adjust based on recent performance momentum
        recent_accuracy = student_profile.get("recent_accuracy", 0.5)
        if recent_accuracy > 0.8:
            target += 0.05  # doing well, push harder
        elif recent_accuracy < 0.4:
            target -= 0.05  # struggling, ease back

        return np.clip(target, 0.1, 0.95)

    def _select_domain(self, student_profile: Dict) -> str:
        """
        Select domain to target student's weakest areas,
        with some exploration of preferred areas.
        """
        cognitive = student_profile.get("cognitive_profile", {})
        preferred = student_profile.get("preferred_domains", [])

        domain_skill_map = {
            "mathematics": ["logical", "spatial", "analytical"],
            "logic": ["logical", "analytical"],
            "science": ["analytical", "creative", "logical"],
            "critical_thinking": ["analytical", "verbal", "creative"],
            "abstract_reasoning": ["abstract", "spatial", "creative"],
        }

        # Score each domain by how much it targets weak skills
        domain_scores = {}
        for domain, skills in domain_skill_map.items():
            weakness_score = sum(
                1.0 - cognitive.get(s, 0.5) for s in skills
            ) / len(skills)
            preference_bonus = 0.1 if domain in preferred else 0
            domain_scores[domain] = weakness_score + preference_bonus

        # Weighted random selection (favor weak domains but allow exploration)
        domains = list(domain_scores.keys())
        scores = np.array(list(domain_scores.values()))
        scores = scores / scores.sum()

        return np.random.choice(domains, p=scores)

    def _select_task_type(
        self, domain: str, difficulty: float, focus_skills: Optional[List[str]]
    ) -> str:
        """Select a task type within the domain."""
        available = TASK_TEMPLATES.get(domain, {})
        if not available:
            return list(TASK_TEMPLATES["logic"].keys())[0]

        if focus_skills:
            # Match task types by reasoning type overlap
            scored = {}
            for task_type, template in available.items():
                overlap = len(
                    set(template["reasoning_types"]) & set(focus_skills)
                )
                scored[task_type] = overlap
            best = max(scored, key=scored.get)
            if scored[best] > 0:
                return best

        # Select based on difficulty and minimum steps
        suitable = [
            tt for tt, tmpl in available.items()
            if tmpl["min_steps"] <= int(difficulty * 10) + 2
        ]

        return np.random.choice(suitable) if suitable else list(available.keys())[0]

    def _generate_content(
        self, domain: str, task_type: str, difficulty: float
    ) -> Dict[str, Any]:
        """
        Generate actual task content. Uses template + procedural generation.
        """
        if domain == "mathematics" and task_type == "pattern_recognition":
            return self._gen_math_pattern(difficulty)
        elif domain == "mathematics" and task_type == "word_problem":
            return self._gen_math_word_problem(difficulty)
        elif domain == "logic" and task_type == "puzzle":
            return self._gen_logic_puzzle(difficulty)
        elif domain == "logic" and task_type == "syllogism":
            return self._gen_syllogism(difficulty)
        elif domain == "science" and task_type == "hypothesis":
            return self._gen_science_hypothesis(difficulty)
        elif domain == "critical_thinking":
            return self._gen_critical_thinking(difficulty)
        elif domain == "abstract_reasoning":
            return self._gen_abstract_reasoning(difficulty)
        else:
            return self._gen_generic_reasoning(domain, difficulty)

    def _gen_math_pattern(self, difficulty: float) -> Dict:
        # Select sequence based on difficulty
        difficulty_sorted = sorted(MATH_SEQUENCES, key=lambda s: len(s[0]))
        idx = min(int(difficulty * len(difficulty_sorted)), len(difficulty_sorted) - 1)
        seq_data = difficulty_sorted[idx]
        sequence, name, rule = seq_data

        # Show fewer terms for higher difficulty
        show_count = max(3, len(sequence) - int(difficulty * 3))
        shown = sequence[:show_count]
        hidden_count = max(2, int(difficulty * 3))

        return {
            "title": f"Sequence Pattern: {name.replace('_', ' ').title()}",
            "problem_statement": (
                f"Identify the pattern in the following sequence and determine "
                f"the next {hidden_count} terms: {shown}. "
                f"Explain the underlying rule governing this sequence and prove "
                f"why your predicted terms are correct."
            ),
            "reference_solution": f"Rule: {rule}. Next terms follow the same pattern.",
            "constraints": ["Show your reasoning step by step", "Identify the general formula if possible"],
            "cognitive_skills": ["inductive", "deductive", "pattern_recognition"],
            "solution_paths": 1,
        }

    def _gen_math_word_problem(self, difficulty: float) -> Dict:
        # Procedurally generate word problems
        if difficulty < 0.4:
            a, b = np.random.randint(5, 50, 2)
            return {
                "title": "Rate and Distance Problem",
                "problem_statement": (
                    f"A train travels at {a} km/h and another travels at {b} km/h "
                    f"in the opposite direction. They start {a * 2 + b * 2} km apart. "
                    f"After how many hours will they meet? Show all reasoning steps."
                ),
                "reference_solution": f"{(a * 2 + b * 2) / (a + b):.2f} hours",
                "cognitive_skills": ["deductive", "analytical"],
            }
        else:
            workers = np.random.randint(3, 8)
            rates = np.random.randint(2, 10, workers)
            return {
                "title": "Collaborative Work Problem",
                "problem_statement": (
                    f"{workers} workers can individually complete a task in "
                    f"{', '.join(str(r) for r in rates)} hours respectively. "
                    f"If they all work together, how long will the task take? "
                    f"What if the fastest worker leaves after half the estimated time?"
                ),
                "reference_solution": f"Combined rate: {sum(1/r for r in rates):.4f} tasks/hour",
                "cognitive_skills": ["deductive", "analytical"],
                "solution_paths": 2,
            }

    def _gen_logic_puzzle(self, difficulty: float) -> Dict:
        suitable = [p for p in LOGIC_PUZZLES if p["difficulty"] <= difficulty + 0.2]
        puzzle = suitable[-1] if suitable else LOGIC_PUZZLES[0]

        return {
            "title": "Logic Deduction Puzzle",
            "problem_statement": f"{puzzle['setup']}\n\nDetermine: {puzzle['question']}.",
            "constraints": [
                "Use only the given information",
                "Show each deduction step explicitly",
                "Eliminate possibilities systematically",
            ],
            "cognitive_skills": ["deductive", "abductive"],
            "solution_paths": 1,
        }

    def _gen_syllogism(self, difficulty: float) -> Dict:
        syllogisms = [
            {
                "premises": "All mammals breathe air. All whales are mammals.",
                "conclusion": "Therefore, all whales breathe air.",
                "valid": True,
            },
            {
                "premises": "Some birds can fly. Penguins are birds.",
                "conclusion": "Therefore, penguins can fly.",
                "valid": False,
                "fallacy": "undistributed middle",
            },
            {
                "premises": "No reptiles are mammals. Some pets are mammals.",
                "conclusion": "Therefore, some pets are not reptiles.",
                "valid": True,
            },
        ]
        idx = min(int(difficulty * len(syllogisms)), len(syllogisms) - 1)
        s = syllogisms[idx]

        return {
            "title": "Syllogistic Reasoning",
            "problem_statement": (
                f"Evaluate the following argument:\n"
                f"Premises: {s['premises']}\n"
                f"Conclusion: {s['conclusion']}\n\n"
                f"Is this argument logically valid? If not, identify the fallacy. "
                f"Construct a valid conclusion from the given premises."
            ),
            "reference_solution": f"Valid: {s['valid']}. {'Fallacy: ' + s.get('fallacy', 'None') if not s['valid'] else ''}",
            "cognitive_skills": ["deductive"],
        }

    def _gen_science_hypothesis(self, difficulty: float) -> Dict:
        suitable = [s for s in SCIENCE_SCENARIOS if s["difficulty"] <= difficulty + 0.2]
        scenario = suitable[-1] if suitable else SCIENCE_SCENARIOS[0]

        return {
            "title": "Scientific Hypothesis Formation",
            "problem_statement": (
                f"Given the following observations:\n{scenario['observations']}\n\n"
                f"1. Formulate a hypothesis that explains ALL observations.\n"
                f"2. Predict what would happen if {scenario['change']}.\n"
                f"3. Design a simple experiment to test your hypothesis.\n"
                f"Show your reasoning for each step."
            ),
            "constraints": [
                "Your hypothesis must account for all observations",
                "Your experiment must be falsifiable",
            ],
            "cognitive_skills": ["inductive", "abductive", "deductive"],
            "solution_paths": 2,
        }

    def _gen_critical_thinking(self, difficulty: float) -> Dict:
        arguments = [
            {
                "text": "Sales of ice cream increase in summer. Crime rates also increase in summer. Therefore, eating ice cream causes crime.",
                "fallacy": "correlation vs causation",
                "difficulty": 0.3,
            },
            {
                "text": "Expert X says product Y is the best. Expert X is paid by company Y. But Expert X has a PhD, so their opinion must be correct.",
                "fallacy": "appeal to authority with conflict of interest",
                "difficulty": 0.5,
            },
            {
                "text": "Either we ban all cars from the city center or air pollution will kill everyone. Since we can't ban all cars, we should do nothing about pollution.",
                "fallacy": "false dilemma",
                "difficulty": 0.6,
            },
        ]

        suitable = [a for a in arguments if a["difficulty"] <= difficulty + 0.2]
        arg = suitable[-1] if suitable else arguments[0]

        return {
            "title": "Argument Analysis & Fallacy Detection",
            "problem_statement": (
                f"Critically analyze the following argument:\n\n"
                f"\"{arg['text']}\"\n\n"
                f"1. Identify the premise(s) and conclusion\n"
                f"2. Identify any logical fallacies\n"
                f"3. Explain why the reasoning is flawed\n"
                f"4. Reconstruct a stronger version of the argument"
            ),
            "reference_solution": f"Fallacy: {arg['fallacy']}",
            "cognitive_skills": ["deductive", "abductive", "analytical"],
        }

    def _gen_abstract_reasoning(self, difficulty: float) -> Dict:
        analogies = [
            ("Book", "Reading", "Fork", "Eating", 0.3),
            ("Architect", "Blueprint", "Composer", "Score", 0.5),
            ("Caterpillar", "Butterfly", "Seed", "Flower", 0.4),
            ("Algorithm", "Problem", "Key", "Lock", 0.6),
            ("Hypothesis", "Theory", "Sketch", "Painting", 0.7),
        ]

        suitable = [a for a in analogies if a[4] <= difficulty + 0.2]
        a = suitable[-1] if suitable else analogies[0]

        return {
            "title": "Analogical Reasoning",
            "problem_statement": (
                f"Complete the analogy and explain your reasoning:\n\n"
                f"{a[0]} is to {a[1]} as {a[2]} is to ___\n\n"
                f"1. Identify the relationship between the first pair\n"
                f"2. Apply that relationship to find the answer\n"
                f"3. Explain why your answer is correct\n"
                f"4. Provide an alternative analogy that follows the same pattern"
            ),
            "reference_solution": f"Answer: {a[3]}",
            "cognitive_skills": ["analogical", "abstract"],
        }

    def _gen_generic_reasoning(self, domain: str, difficulty: float) -> Dict:
        return {
            "title": f"Reasoning Challenge ({domain.replace('_', ' ').title()})",
            "problem_statement": (
                f"Consider the following scenario in the domain of {domain}:\n\n"
                f"Given that certain premises hold true, derive a conclusion "
                f"using at least {max(3, int(difficulty * 8))} explicit reasoning steps. "
                f"Each step must state what type of reasoning you are applying "
                f"(deductive, inductive, abductive, or analogical) and why."
            ),
            "cognitive_skills": ["deductive", "inductive"],
        }

    def _generate_hints(
        self, content: Dict, difficulty: float
    ) -> List[str]:
        """Generate progressive hints — fewer and vaguer at higher difficulty."""
        base_hints = [
            "Break the problem into smaller sub-problems",
            "Identify what information is given and what is asked",
            "Consider what type of reasoning applies best here",
        ]

        # Fewer hints at higher difficulty
        num_hints = max(1, int((1 - difficulty) * 3))
        return base_hints[:num_hints]

    def generate_for_self_play(self, difficulty: float) -> Dict[str, Any]:
        """Generate a task for self-play (no student profile needed)."""
        domain = np.random.choice(list(TASK_TEMPLATES.keys()))
        return self.generate_task(
            student_profile={
                "difficulty_comfort_zone": difficulty,
                "cognitive_profile": {k: 0.5 for k in ["logical", "spatial", "verbal", "abstract", "analytical", "creative"]},
            },
            target_difficulty=difficulty,
            target_domain=domain,
        )

    def get_stats(self) -> Dict[str, Any]:
        return {
            "version": self.version,
            "tasks_generated": self.tasks_generated,
            "recent_domains": [
                h["domain"] for h in self.generation_history[-10:]
            ],
            "recent_difficulties": [
                h["difficulty"] for h in self.generation_history[-10:]
            ],
        }
