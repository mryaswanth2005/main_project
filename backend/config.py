"""
Configuration module for the Self-Evolving AI Learning System.
Loads environment variables and provides typed settings.
"""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "postgresql+asyncpg://postgres:password@localhost:5432/evodb"
    MONGO_URL: str = "mongodb://localhost:27017"
    MONGO_DB_NAME: str = "evodb_traces"

    # Auth
    SECRET_KEY: str = "dev-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    # R-Zero Framework
    RZERO_REASONING_DEPTH: int = 5
    RZERO_SELF_PLAY_ITERATIONS: int = 100
    RZERO_REWARD_REASONING_WEIGHT: float = 0.7
    RZERO_REWARD_CORRECTNESS_WEIGHT: float = 0.3
    RZERO_EVOLUTION_INTERVAL: int = 50

    # Agent Config
    CHALLENGER_CREATIVITY: float = 0.8
    SOLVER_MAX_REASONING_STEPS: int = 10
    SOLVER_META_COGNITION_ENABLED: bool = True

    class Config:
        env_file = ".env"


settings = Settings()
