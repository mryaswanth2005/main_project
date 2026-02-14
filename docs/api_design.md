# API Design Reference

## Base URL
```
http://localhost:8000
```

## Authentication
All endpoints except `/api/auth/register`, `/api/auth/login`, and `/health` require a Bearer token.

```
Authorization: Bearer <jwt_token>
```

---

## Endpoints

### POST /api/auth/register
Create a new student account.
```json
// Request
{
  "email": "student@example.com",
  "password": "securepass123",
  "name": "Alice"
}

// Response 200
{
  "id": "uuid",
  "email": "student@example.com",
  "name": "Alice",
  "current_level": "novice",
  "total_tasks_completed": 0,
  "average_score": 0.0,
  "cognitive_profile": {},
  "learning_velocity": 0.0,
  "created_at": "2024-01-01T00:00:00Z"
}
```

### POST /api/auth/login
Authenticate and receive JWT token.
```json
// Request (form-data)
username=student@example.com
password=securepass123

// Response 200
{
  "access_token": "eyJ...",
  "token_type": "bearer"
}
```

### GET /api/auth/me
Get current student profile.
```json
// Response 200
{
  "id": "uuid",
  "email": "student@example.com",
  "name": "Alice",
  "current_level": "intermediate",
  "total_tasks_completed": 42,
  "average_score": 0.73,
  "cognitive_profile": {
    "analytical_thinking": 0.8,
    "pattern_recognition": 0.65,
    "logical_deduction": 0.72,
    "creative_reasoning": 0.58,
    "metacognition": 0.61
  },
  "learning_velocity": 0.03,
  "created_at": "2024-01-01T00:00:00Z"
}
```

---

### POST /api/tasks/generate
Generate an AI-crafted reasoning task adapted to the student.
```json
// Request
{
  "preferred_domain": "mathematics"  // optional
}

// Response 200
{
  "id": "uuid",
  "title": "Pattern Recognition: Fibonacci Variant",
  "domain": "mathematics",
  "difficulty": 0.55,
  "problem_statement": "Find the next three numbers: 2, 5, 12, 27, ...",
  "constraints": ["Show your reasoning process", "Identify the pattern rule"],
  "hints": ["Look at the relationship between consecutive terms"],
  "reasoning_steps_expected": 4,
  "time_limit_seconds": 300,
  "created_at": "2024-01-01T00:00:00Z"
}
```

### POST /api/tasks/submit
Submit an answer with reasoning steps for evaluation.
```json
// Request
{
  "task_id": "uuid",
  "answer": "58, 121, 248",
  "reasoning_steps": [
    {
      "step": 1,
      "description": "Compute ratios: 5/2=2.5, 12/5=2.4, 27/12=2.25",
      "logic_type": "inductive"
    },
    {
      "step": 2,
      "description": "The pattern is: each term = previous × 2 + 1, then +2, then +3...",
      "logic_type": "deductive"
    }
  ],
  "time_spent_seconds": 180
}

// Response 200
{
  "task_id": "uuid",
  "is_correct": true,
  "overall_score": 0.82,
  "correctness_score": 0.9,
  "reasoning_depth_score": 0.85,
  "reasoning_quality_score": 0.78,
  "creativity_score": 0.7,
  "efficiency_score": 0.88,
  "feedback": {
    "summary": "Strong analytical approach with clear pattern identification.",
    "strengths": ["Systematic ratio analysis", "Clear step progression"],
    "weaknesses": ["Could explore alternative pattern hypotheses"],
    "next_steps": ["Try generating the sequence formula algebraically"],
    "meta_cognitive_prompt": "What would change if the pattern had 2 rules?"
  },
  "level_change": null
}
```

### GET /api/tasks/history?limit=20&offset=0
Get past task attempts.

---

### GET /api/diagnostics/questions
Get 12 diagnostic questions for initial assessment.
```json
// Response 200
[
  {
    "id": "diag_math_easy_1",
    "domain": "mathematics",
    "difficulty": "easy",
    "question": "What is the next number: 2, 6, 18, 54, ...?"
  }
  // ... 11 more questions
]
```

### POST /api/diagnostics/submit
Submit diagnostic answers for initial level placement.
```json
// Request
{
  "answers": [
    {
      "question_id": "diag_math_easy_1",
      "answer": "162",
      "reasoning": "Each number is multiplied by 3",
      "time_spent": 30
    }
    // ... more answers
  ]
}

// Response 200
{
  "estimated_level": "intermediate",
  "cognitive_profile": {
    "analytical_thinking": 0.7,
    "pattern_recognition": 0.65
  },
  "domain_scores": {
    "mathematics": 0.8,
    "logic": 0.6
  },
  "overall_ability": 0.65,
  "recommendations": [
    "Focus on abstract reasoning tasks",
    "Practice multi-step logical deduction"
  ]
}
```

---

### GET /api/analytics/progress
Full learning progress analytics.

### GET /api/analytics/metrics?window_size=20
Performance metric snapshots.

### GET /api/analytics/retention
Domain-level memory retention data.

### GET /api/analytics/system-status
R-Zero agent health and evolution status.

### POST /api/analytics/trigger-evolution
Manually trigger an evolution epoch (self-play + model update).

---

## Error Responses
```json
{
  "detail": "Error description"
}
```

| Status | Meaning              |
|--------|----------------------|
| 400    | Bad request          |
| 401    | Unauthorized         |
| 404    | Resource not found   |
| 500    | Internal server error|
