"""BugSense API.  Run from the repository root:  uvicorn backend.main:app --reload"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from backend import config, models, nlp_service  # noqa: F401  (models registers the tables)
from backend.database import Base, engine
from backend.routers import auth, bugs, dashboard, profile, projects

log = logging.getLogger("bugsense")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if config.AUTO_CREATE_TABLES:
        Base.metadata.create_all(engine)
    for project in ("firefox", "vscode"):
        try:
            nlp_service.get_detector().get_bundle(project)
        except FileNotFoundError:
            log.warning("No %s vectorizer. Run: python -m src.nlp.vectorizer --project %s",
                        project, project)
    yield


app = FastAPI(title="BugSense API", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=config.CORS_ORIGINS,
                   allow_methods=["*"], allow_headers=["Authorization", "Content-Type"])


@app.exception_handler(HTTPException)
async def http_error(_request, exc: HTTPException):
    return JSONResponse({"message": exc.detail}, status_code=exc.status_code, headers=exc.headers)


@app.exception_handler(RequestValidationError)
async def validation_error(_request, exc: RequestValidationError):
    errors = {str(e["loc"][-1]): e["msg"].removeprefix("Value error, ") for e in exc.errors()}
    return JSONResponse({"message": next(iter(errors.values()), "Invalid request."),
                         "errors": errors}, status_code=422)


for module in (auth, profile, dashboard, projects, bugs):
    app.include_router(module.router)

config.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=config.UPLOAD_DIR), name="uploads")
