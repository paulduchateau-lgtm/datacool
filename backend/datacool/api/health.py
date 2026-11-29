"""Response of ``GET /api/v1/health``."""

from pydantic import BaseModel


class HealthNer(BaseModel):
    model: str
    available: bool  # installed and loadable (no recorded load failure)
    reason: str | None  # stable code when unavailable
    loaded: bool  # the model's process is running (ADR 0019); health never starts it


class Health(BaseModel):
    status: str
    version: str
    mode: str
    ner: HealthNer
