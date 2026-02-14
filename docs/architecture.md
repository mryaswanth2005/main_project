# Architecture Documentation

## Self-Evolving AI Learning & Assessment System — R-Zero Framework

---

## 1. System Overview

The R-Zero Learning System is a full-stack intelligent tutoring platform that uses **self-evolving AI agents** to adapt reasoning challenges to each student's cognitive growth trajectory. Unlike traditional assessment systems that measure memorization, R-Zero focuses on **reasoning ability** through a dual-agent architecture that itself evolves via competitive self-play.

### Core Philosophy
> "Improve reasoning ability, not memorization, using autonomous AI agents."

- **Reasoning-first evaluation**: Reasoning quality is weighted 70%, correctness only 30%
- **Self-evolution**: Agents improve through competitive self-play (ELO-rated tournaments)
- **Adaptive difficulty**: IRT + Zone of Proximal Development targeting
- **Longitudinal tracking**: EvoDB captures the full cognitive growth trajectory

---

## 2. Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                      FRONTEND (Next.js 14)                      │
│  ┌──────────┐ ┌──────────┐ ┌──────────────┐ ┌──────────────┐  │
│  │Dashboard │ │  Tasks   │ │  Diagnostic  │ │  Analytics   │  │
│  └────┬─────┘ └────┬─────┘ └──────┬───────┘ └──────┬───────┘  │
│       └─────────────┴──────────────┴────────────────┘          │
│                          API Client                             │
└────────────────────────────┬────────────────────────────────────┘
                             │ REST/JSON
┌────────────────────────────┴────────────────────────────────────┐
│                    BACKEND (FastAPI)                             │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │ API Layer: auth.py | tasks.py | diagnostics.py | analytics│  │
│  └────────────────────────────┬─────────────────────────────┘  │
│  ┌────────────────────────────┴─────────────────────────────┐  │
│  │              SERVICE LAYER                                │  │
│  │  ┌──────────────────┐  ┌────────────────────┐            │  │
│  │  │ AdaptiveDifficulty│  │ DiagnosticService  │            │  │
│  │  │ (IRT + ZPD)      │  │ (12-Q Assessment)  │            │  │
│  │  └──────────────────┘  └────────────────────┘            │  │
│  │  ┌──────────────────────────────────────────┐            │  │
│  │  │ EvaluationService (Orchestrator)          │            │  │
│  │  └──────────────────────────────────────────┘            │  │
│  └──────────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │              AGENT LAYER                                  │  │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────────┐  │  │
│  │  │ Challenger   │  │   Solver    │  │ MetaCognitive   │  │  │
│  │  │ Agent        │◄─┤   Agent     │  │ Loop            │  │  │
│  │  │ (Generator)  │  │ (Evaluator) │  │ (3-Level Orch.) │  │  │
│  │  └──────┬───────┘  └──────┬──────┘  └───────┬─────────┘  │  │
│  │         └─────────────────┴─────────────────┘             │  │
│  │                     R-ZERO FRAMEWORK                      │  │
│  │  ┌──────────────┐ ┌──────────────┐ ┌──────────────────┐  │  │
│  │  │ Reasoning    │ │  Reward      │ │   Self-Play      │  │  │
│  │  │ Network      │ │  Model       │ │   Engine         │  │  │
│  │  │ (Transformer)│ │ (6-dim)      │ │  (ELO + PID)     │  │  │
│  │  └──────────────┘ └──────────────┘ └──────────────────┘  │  │
│  └──────────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │              EvoDB (Evolutionary Database)                 │  │
│  │  ┌──────────────┐ ┌──────────────┐ ┌──────────────────┐  │  │
│  │  │ Knowledge    │ │   Metrics    │ │   Retention      │  │  │
│  │  │ Base         │ │   Engine     │ │   Tracker        │  │  │
│  │  └──────┬───────┘ └──────┬───────┘ └───────┬──────────┘  │  │
│  └─────────┴────────────────┴─────────────────┴──────────────┘  │
└────────────────────┬──────────────────────┬─────────────────────┘
                     │                      │
            ┌────────┴────────┐    ┌────────┴────────┐
            │   PostgreSQL    │    │    MongoDB       │
            │ (Structured)    │    │ (Reasoning       │
            │ Students, Tasks │    │  Traces, Evo     │
            │ Attempts, etc.  │    │  Logs)           │
            └─────────────────┘    └─────────────────┘
```

---

## 3. R-Zero Framework

### 3.1 Reasoning Network (PyTorch)
- **Architecture**: Transformer-based neural net (4 layers, 8 heads, 512 hidden dim)
- **Components**: Task encoder → Reasoning transformer → Step predictor + Confidence head + Depth value head
- **Training**: REINFORCE with learned baseline (advantage = reward - value-estimate)
- **Evolution**: Adaptive learning rate + weight adjustment via performance tracking

### 3.2 Reward Model (6 Dimensions)
| Dimension      | Weight | Description                                    |
|---------------|--------|------------------------------------------------|
| Depth         | 0.25   | Number of reasoning steps & backtracking        |
| Coherence     | 0.20   | Logical consistency between steps               |
| Diversity     | 0.15   | Variety of reasoning strategies used            |
| Efficiency    | 0.10   | Solution path economy                          |
| Metacognition | 0.15   | Self-monitoring, error detection, reflection    |
| Correctness   | 0.15   | Final answer accuracy                          |

Weights are **self-adapting** based on correlation with learning velocity.

### 3.3 Self-Play Engine
- **ELO Rating System**: Challenger and Solver agents have independent ELO ratings
- **PID Controller**: Adjusts task difficulty to maintain 60% solver success rate
- **Tournament Protocol**: Round-robin matches → extract training data → update models
- **Result**: Both agents co-evolve — Challenger makes harder tasks, Solver gets better at evaluating

---

## 4. Agent Architecture

### 4.1 Challenger Agent (Task Generation)
- Generates reasoning tasks across 6 domains (math, logic, science, critical thinking, abstract reasoning, language)
- Uses **task templates** with procedural content generation
- Targets the student's **Zone of Proximal Development** (55-75% success rate)
- Considers domain weaknesses, learning velocity, and time-since-last-practice

### 4.2 Solver Agent (Evaluation)
- Multi-dimensional evaluation scoring:
  - Correctness (0.25): Exact, numeric, keyword matching with partial credit
  - Reasoning Depth (0.30): Quality and quantity of reasoning steps
  - Reasoning Quality (0.20): Coherence and rigor assessment
  - Creativity (0.15): Novel approaches and non-obvious connections
  - Efficiency (0.10): Time and step economy
- Generates meta-cognitive feedback (strengths, weaknesses, next steps)

### 4.3 Meta-Cognitive Loop (3 Levels)
1. **Task Level**: Process individual interactions → update student profile → record to EvoDB
2. **Session Level**: Aggregate patterns → compute windowed metrics → adjust difficulty model
3. **Evolution Level**: Run self-play tournament → train R-Zero framework → evolve agents

---

## 5. Data Model

### PostgreSQL Tables
| Table              | Purpose                                              |
|-------------------|------------------------------------------------------|
| `students`         | Profile, level, cognitive metrics, learning velocity |
| `tasks`            | Generated reasoning challenges                       |
| `task_attempts`    | Student submissions with multi-dimensional scores    |
| `performance_metrics` | Windowed aggregate statistics                    |
| `agent_evolution`  | Self-play results and model improvement logs         |

### MongoDB Collections
| Collection        | Purpose                                              |
|-------------------|------------------------------------------------------|
| `reasoning_traces` | Full step-by-step reasoning trees                   |
| `task_outcomes`    | Detailed evaluation results                          |
| `evolution_logs`   | Tournament data and agent evolution history          |

---

## 6. Adaptive Difficulty System

### Item Response Theory (2PL Model)
$$P(\theta) = \frac{1}{1 + e^{-a(\theta - b)}}$$

Where:
- $\theta$ = student ability
- $b$ = item difficulty
- $a$ = discrimination parameter

**Optimal difficulty** is calculated where the information function peaks — maximum diagnostic value for the student's current ability.

### Zone of Proximal Development
The system targets tasks where student success probability is 55-75% — challenging enough to promote growth but not so hard as to cause frustration.

### Emotional State Inference
- **Frustrated**: Recent accuracy < 30% → reduce difficulty by 0.1
- **Bored**: Recent accuracy > 85% → increase difficulty by 0.1
- **Flow**: Accuracy 40-80% → optimal state, maintain trajectory

---

## 7. Retention & Memory Model

### Forgetting Curve
$$R(t) = e^{-t/S}$$

- $R$ = retention probability
- $t$ = time since last practice (days)
- $S$ = memory stability (increases with practice)

### Optimal Review Scheduling
Reviews are scheduled when $R(t)$ drops below 85%, using the formula:
$$t_{review} = -S \cdot \ln(0.85)$$

Stability $S$ scales with practice count using a logarithmic growth model.

---

## 8. API Design

### Authentication
- `POST /api/auth/register` — Create student account
- `POST /api/auth/login` — JWT token authentication
- `GET /api/auth/me` — Current profile

### Tasks
- `POST /api/tasks/generate` — AI-generated reasoning challenge
- `POST /api/tasks/submit` — Submit answer with reasoning steps
- `GET /api/tasks/history` — Past attempts

### Diagnostics
- `GET /api/diagnostics/questions` — 12-question assessment
- `POST /api/diagnostics/submit` — Process diagnostic results

### Analytics
- `GET /api/analytics/progress` — Full progress report
- `GET /api/analytics/metrics` — Metric snapshots
- `GET /api/analytics/retention` — Domain retention data
- `GET /api/analytics/system-status` — R-Zero agent status
- `POST /api/analytics/trigger-evolution` — Manual evolution trigger

---

## 9. Technology Stack

| Layer      | Technology                        | Purpose                     |
|-----------|-----------------------------------|-----------------------------|
| Frontend  | Next.js 14, TypeScript, Tailwind | Interactive learning portal |
| Charts    | Recharts                          | Analytics visualizations    |
| Backend   | FastAPI, Python 3.11+            | Async API server            |
| ORM       | SQLAlchemy 2.0 (async)           | PostgreSQL interface        |
| AI/ML     | PyTorch                           | Reasoning neural network    |
| Auth      | JWT (python-jose)                 | Token authentication        |
| DB (SQL)  | PostgreSQL 16                     | Structured data             |
| DB (NoSQL)| MongoDB 7                         | Reasoning traces            |
| Deploy    | Docker Compose                    | Container orchestration     |

---

## 10. Getting Started

```bash
# 1. Clone & configure
cp .env.example .env
# Edit .env with your secrets

# 2. Start with Docker
docker-compose up -d

# 3. Or run locally:
# Backend
cd backend
pip install -r requirements.txt
uvicorn main:app --reload

# Frontend
cd frontend
npm install
npm run dev
```

Access the app at `http://localhost:3000`
