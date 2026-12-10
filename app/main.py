"""FastAPI application entrypoint."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.api.openapi_meta import OPENAPI_DESCRIPTION, OPENAPI_TAGS
from app.api.routes import router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.services.startup import ensure_bootstrap_task

STATIC_DIR = Path(__file__).resolve().parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    configure_logging(settings.log_level)
    await ensure_bootstrap_task()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        description=OPENAPI_DESCRIPTION,
        version="0.1.0",
        openapi_url="/openapi.json",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_tags=OPENAPI_TAGS,
        lifespan=lifespan,
    )
    app.include_router(router)

    def custom_openapi():
        if app.openapi_schema:
            return app.openapi_schema
        from fastapi.openapi.utils import get_openapi

        schema = get_openapi(
            title=app.title,
            version=app.version,
            description=app.description,
            routes=app.routes,
            tags=OPENAPI_TAGS,
        )
        schema["components"]["securitySchemes"] = {
            "X-API-Key": {
                "type": "apiKey",
                "in": "header",
                "name": "X-API-Key",
                "description": "Demo: general_key, hr_key, or finance_key",
            }
        }
        for path, methods in schema.get("paths", {}).items():
            if path in {"/health", "/ui", "/", "/openapi.json"}:
                continue
            for details in methods.values():
                if isinstance(details, dict):
                    details.setdefault("security", [{"X-API-Key": []}])
        app.openapi_schema = schema
        return app.openapi_schema

    app.openapi = custom_openapi  # type: ignore[method-assign]

    if STATIC_DIR.is_dir():
        app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    @app.get("/", include_in_schema=False)
    async def root() -> RedirectResponse:
        return RedirectResponse(url="/ui")

    @app.get("/ui", include_in_schema=False)
    async def web_ui() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    return app


app = create_app()