# Self-Evolving AI Learning and Assessment System (R-Zero Framework)

## Overview
An intelligent student learning portal that improves reasoning ability through autonomous AI agents using the R-Zero self-evolving framework. This system focuses on cognitive growth and reasoning intelligence, not memorization.

## Architecture
```
┌─────────────────────────────────────────────────────────┐
│                    Frontend (Next.js)                      │
│  Login │ Dashboard │ Tasks │ Analytics │ Diagnostic       │
└──────────────────────┬──────────────────────────────────┘
                       │ REST/WebSocket
┌──────────────────────┴──────────────────────────────────┐
│                  FastAPI Backend                          │
│  Auth │ Students │ Tasks │ Analytics │ Diagnostics        │
└──┬───────────┬──────────────┬───────────────────────────┘
   │           │              │
┌──┴──┐  ┌────┴────┐  ┌─────┴──────┐
│R-Zero│  │Challenger│  │   Solver   │
│Engine│  │  Agent   │  │   Agent    │
└──┬──┘  └────┬────┘  └─────┬──────┘
   │          │              │
   └──────────┴──────┬───────┘
                     │
          ┌──────────┴──────────┐
          │    EvoDB Layer       │
          │ PostgreSQL + MongoDB │
          └─────────────────────┘
```

## Quick Start

### Backend
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

### Docker
```bash
docker-compose up -d
```

## Tech Stack
- **Backend**: Python 3.11+, FastAPI, SQLAlchemy
- **AI/ML**: PyTorch, R-Zero Framework (custom)
- **Database**: PostgreSQL (structured), MongoDB (traces)
- **Frontend**: Next.js 14, TypeScript, Tailwind CSS, Recharts
- **Auth**: JWT-based authentication

## Project Structure
```
main_project/
├── backend/
│   ├── agents/           # Challenger & Solver agents
│   │   └── r_zero/       # R-Zero framework implementation
│   ├── api/              # FastAPI route handlers
│   ├── database/         # ORM models & schemas
│   ├── evodb/            # Evolutionary knowledge base
│   └── services/         # Business logic services
├── frontend/
│   └── src/
│       ├── app/          # Next.js pages
│       ├── components/   # React components
│       └── lib/          # API client & types
├── docs/                 # Architecture documentation
└── docker-compose.yml
```
