
from pathlib import Path

from fastapi import FastAPI, Depends, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.config import settings
from backend.database import get_db

from backend.routes.auth import router as auth_router
from backend.routes.wallet import router as wallet_router
from backend.routes.transfer import router as transfer_router
from backend.routes.admin import router as admin_router
from backend.routes.lab import router as lab_router


BASE_DIR = Path(__file__).resolve().parent.parent

FRONTEND_DIR = BASE_DIR / "frontend"


app = FastAPI(
    title=settings.APP_NAME,
    description="NexaWallet Academic Application",
    version="1.0.0",
)


app.include_router(auth_router)
app.include_router(wallet_router)
app.include_router(transfer_router)
app.include_router(admin_router)
app.include_router(lab_router)

app.mount(
    "/static",
    StaticFiles(directory=str(FRONTEND_DIR)),
    name="static"
)


@app.get("/")
def home():
    return FileResponse(
        FRONTEND_DIR / "index.html"
    )


@app.get("/lab")
def race_condition_lab():
    return FileResponse(
        FRONTEND_DIR / "lab.html"
    )



@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": settings.APP_NAME
    }


@app.get("/health/database")
def database_health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))

        return {
            "database": "connected",
            "status": "healthy"
        }

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Database connection failed"
        )

