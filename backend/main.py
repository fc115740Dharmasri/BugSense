"""BugSense API.  Run from the repository root:  uvicorn backend.main:app --reload"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func, select, text

from backend import config, models, nlp_service  # noqa: F401  (models registers all 15 tables)
from backend.database import Base, SessionLocal, engine
from backend.models import ProjectCategory
from backend.routers import auth, bugs, categories, dashboard, profile, projects
from src.nlp.vectorizer import SUPPORTED_PROJECTS

log = logging.getLogger("bugsense")

_SQLITE_LEADER_GUARD_TRIGGER = """
CREATE TRIGGER IF NOT EXISTS trg_prevent_leader_delete
BEFORE DELETE ON collaboration_members
FOR EACH ROW
WHEN OLD.is_leader = 1
  AND EXISTS (SELECT 1 FROM collaboration_accounts WHERE id = OLD.collaboration_id)
BEGIN
    SELECT RAISE(ABORT, 'Team leader cannot be deleted.');
END;
"""

_SQLITE_LEADER_DEMOTION_TRIGGER = """
CREATE TRIGGER IF NOT EXISTS trg_prevent_leader_demotion
BEFORE UPDATE OF is_leader ON collaboration_members
FOR EACH ROW
WHEN OLD.is_leader = 1 AND NEW.is_leader = 0
BEGIN
    SELECT RAISE(ABORT, 'Team leader cannot be demoted.');
END;
"""


def _init_database() -> None:
    if config.AUTO_CREATE_TABLES:
        Base.metadata.create_all(engine)
        if config.DATABASE_URL.startswith("sqlite"):
            with engine.begin() as conn:
                conn.execute(text(_SQLITE_LEADER_GUARD_TRIGGER))
                conn.execute(text(_SQLITE_LEADER_DEMOTION_TRIGGER))
    with SessionLocal() as db:
        categories.seed_categories(db)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    _init_database()
    for project in SUPPORTED_PROJECTS:
        try:
            nlp_service.get_detector().get_bundle(project)
        except FileNotFoundError:
            log.warning(
                "No %s vectorizer. Run: python -m src.nlp.vectorizer --project %s",
                project,
                project,
            )
    yield


app = FastAPI(title="BugSense API", version="1.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.exception_handler(HTTPException)
async def http_error(_request, exc: HTTPException):
    return JSONResponse({"message": exc.detail}, status_code=exc.status_code, headers=exc.headers)


@app.exception_handler(RequestValidationError)
async def validation_error(_request, exc: RequestValidationError):
    errors = {str(e["loc"][-1]): e["msg"].removeprefix("Value error, ") for e in exc.errors()}
    return JSONResponse(
        {"message": next(iter(errors.values()), "Invalid request."), "errors": errors},
        status_code=422,
    )


@app.get("/api/health", tags=["health"])
def health():
    with SessionLocal() as db:
        cat_count = db.scalar(select(func.count()).select_from(ProjectCategory)) or 0
    loaded = sorted(nlp_service.get_detector()._bundles.keys())
    return {
        "status": "ok",
        "database": "connected",
        "categories_count": cat_count,
        "loaded_vectorizers": loaded,
        "version": "1.1.0",
    }


for module in (auth, categories, profile, dashboard, projects, bugs):
    app.include_router(module.router)

config.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=config.UPLOAD_DIR), name="uploads")
