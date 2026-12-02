from datetime import datetime
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class ErrorDetail(BaseModel):
    """Structured error payload returned by API error handlers."""

    code: str = Field(..., description="Machine-readable error code")
    message: str = Field(..., description="Human-readable error message")
    details: Optional[Any] = Field(default=None, description="Optional diagnostic details")


class ErrorResponse(BaseModel):
    """Standardized error envelope."""

    success: bool = False
    error: ErrorDetail
    timestamp: datetime


class HealthResponse(BaseModel):
    """Basic liveness health check response."""

    status: str
    service: str
    version: str
    environment: str
    timestamp: datetime


class ReadinessResponse(BaseModel):
    """Readiness check response including stack and configuration status."""

    status: str
    service: str
    version: str
    environment: str
    timestamp: datetime
    checks: Dict[str, Any]
