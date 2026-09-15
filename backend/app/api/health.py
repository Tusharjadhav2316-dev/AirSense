from fastapi import APIRouter
from sqlalchemy import text
from app.core.config import settings
from app.core.database import engine

router = APIRouter()

@router.get("/health", tags=["Health"])
async def health_check():
    db_status = "healthy"
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as exc:
        db_status = f"degraded ({type(exc).__name__})"

    return {
        "status": "ok" if db_status == "healthy" else "degraded",
        "app": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "database": {
            "type": settings.DATABASE_URL.split(":///")[0],
            "status": db_status
        },
        "services": {
            "rag": "ready",
            "telemetry_provider": "open-meteo"
        }
    }

