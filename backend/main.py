"""BugSense API.  Run from the repository root:  uvicorn backend.main:app --reload"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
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


app = FastAPI(
    title="BugSense API",
    version="1.1.0",
    lifespan=lifespan,
    docs_url="/docs" if config.ENABLE_API_DOCS else None,
    redoc_url="/redoc" if config.ENABLE_API_DOCS else None,
    openapi_url="/openapi.json" if config.ENABLE_API_DOCS else None,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.middleware("http")
async def security_headers_middleware(request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault(
        "Permissions-Policy", "camera=(), microphone=(), geolocation=()"
    )
    path = request.url.path
    if path.startswith("/uploads"):
        # Prevent polyglot/MIME-sniffed active content execution on user uploads
        response.headers["Content-Security-Policy"] = "default-src 'none'; sandbox"
        response.headers.setdefault("Cache-Control", "private, max-age=3600")
    elif path.startswith("/api"):
        response.headers.setdefault("Cache-Control", "no-store")
    return response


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


@app.exception_handler(Exception)
async def unhandled_error(_request, exc: Exception):
    log.exception("Unhandled backend exception: %s", type(exc).__name__)
    return JSONResponse(
        {"message": "An internal server error occurred."},
        status_code=500,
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

_ALLOWED_UPLOAD_MEDIA_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".webp": "image/webp",
}


@app.get("/uploads/{filename}", include_in_schema=False)
def serve_upload(filename: str):
    """Serve validated user avatar images with strict path confinement and sandbox headers."""
    safe_name = config.Path(filename).name if hasattr(config, "Path") else None
    if safe_name is None:
        from pathlib import Path
        safe_name = Path(filename).name
    if safe_name != filename or "/" in filename or "\\" in filename:
        raise HTTPException(404, "File not found.")
    ext = safe_name[safe_name.rfind("."):].lower() if "." in safe_name else ""
    media_type = _ALLOWED_UPLOAD_MEDIA_TYPES.get(ext)
    if media_type is None:
        raise HTTPException(404, "File not found.")
    upload_root = config.UPLOAD_DIR.resolve()
    target = (upload_root / safe_name).resolve()
    if target.parent != upload_root or not target.is_file():
        raise HTTPException(404, "File not found.")
    return FileResponse(
        target,
        media_type=media_type,
        headers={
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'none'; sandbox",
            "Cache-Control": "private, max-age=3600",
        },
    )


config.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
