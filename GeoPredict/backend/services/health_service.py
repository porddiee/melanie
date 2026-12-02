from datetime import datetime, timezone
from typing import Any, Dict

import numpy as np
import pandas as pd
import sklearn

from app.config import Settings
from schemas.common import HealthResponse, ReadinessResponse


def get_liveness_status(settings: Settings) -> HealthResponse:
    """Return basic liveness status for the API service."""
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
        timestamp=datetime.now(timezone.utc),
    )


def get_readiness_status(settings: Settings) -> ReadinessResponse:
    """Return readiness status including ML stack and database configuration checks."""
    database_configured = bool(settings.database_url)
    supabase_configured = bool(settings.supabase_url and settings.supabase_anon_key)

    checks: Dict[str, Any] = {
        "ml_stack": {
            "status": "ok",
            "pandas": pd.__version__,
            "numpy": np.__version__,
            "scikit_learn": sklearn.__version__,
        },
        "database": {
            "status": "configured" if database_configured else "not_configured",
            "configured": database_configured,
        },
        "supabase": {
            "status": "configured" if supabase_configured else "not_configured",
            "configured": supabase_configured,
        },
    }

    return ReadinessResponse(
        status="ready",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
        timestamp=datetime.now(timezone.utc),
        checks=checks,
    )
