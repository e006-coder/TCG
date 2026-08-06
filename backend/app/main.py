from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.routers.analysis import router as analysis_router
from app.api.routers.auth import router as auth_router
from app.api.routers.opportunities import router as opportunities_router
from app.api.routers.recommendations import router as recommendations_router

app = FastAPI(title="TIP - Trading Card Intelligence Platform")

app.include_router(auth_router, prefix="/api/v1")
app.include_router(analysis_router, prefix="/api/v1")
app.include_router(recommendations_router, prefix="/api/v1")
app.include_router(opportunities_router, prefix="/api/v1")

STATIC_DIR = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
