"""
Self-Evolving AI Learning and Assessment System
=================================================
FastAPI main application entry point.

Initializes databases, mounts API routes, and configures
the meta-cognitive loop for autonomous agent evolution.
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging

from database.connection import init_postgres, init_mongo, close_connections
from agents.meta_cognitive import get_meta_cognitive_loop
from api import auth, tasks, diagnostics, analytics

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)-30s | %(levelname)-8s | %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle: startup and shutdown."""
    logger.info("=" * 60)
    logger.info("  Self-Evolving AI Learning System — Starting")
    logger.info("=" * 60)

    # Initialize databases
    try:
        await init_postgres()
        logger.info("PostgreSQL initialized")
    except Exception as e:
        logger.warning(f"PostgreSQL init skipped: {e}")

    try:
        await init_mongo()
        logger.info("MongoDB initialized")
    except Exception as e:
        logger.warning(f"MongoDB init skipped: {e}")

    # Initialize the Meta-Cognitive Loop (starts agents)
    loop = get_meta_cognitive_loop()
    logger.info(
        f"Meta-Cognitive Loop ready | "
        f"Challenger v{loop.challenger.version} | "
        f"Solver v{loop.solver.version}"
    )

    yield

    # Shutdown
    logger.info("Shutting down...")
    await close_connections()


# ── Create App ────────────────────────────────────────────
app = FastAPI(
    title="Self-Evolving AI Learning System",
    description=(
        "Intelligent learning portal using R-Zero framework for "
        "reasoning-first education through autonomous AI agents."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount routes
app.include_router(auth.router)
app.include_router(tasks.router)
app.include_router(diagnostics.router)
app.include_router(analytics.router)


@app.get("/")
async def root():
    return {
        "system": "Self-Evolving AI Learning and Assessment System",
        "framework": "R-Zero",
        "version": "1.0.0",
        "endpoints": {
            "auth": "/api/auth",
            "tasks": "/api/tasks",
            "diagnostic": "/api/diagnostic",
            "analytics": "/api/analytics",
            "docs": "/docs",
        },
    }


@app.get("/health")
async def health():
    loop = get_meta_cognitive_loop()
    return {
        "status": "healthy",
        "agents": {
            "challenger": loop.challenger.version,
            "solver": loop.solver.version,
        },
        "r_zero_iteration": loop.r_zero.iteration,
        "total_interactions": loop.total_interactions,
    }
