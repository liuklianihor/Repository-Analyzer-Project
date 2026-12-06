import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.container import Container
from app.infrastructure.db.migrate import apply_light_migrations
from app.infrastructure.db.models import Base
from app.presentation.errors import register_error_handlers
from app.presentation.routers import admin, auth, repositories, stats

logging.basicConfig(level=logging.INFO)


def create_app(container: Container | None = None) -> FastAPI:
    container = container or Container.from_settings(get_settings())

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        apply_light_migrations(container.engine)  # додає нові колонки в існуючі таблиці
        Base.metadata.create_all(container.engine) 
        yield

    app = FastAPI(
        title="Repository-Analyzer-Project",
        description="Аналіз Git-репозиторіїв та активності команди розробників (лише читання GitHub).",
        version="0.1.0",
        lifespan=lifespan,
    )
    app.state.container = container
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[o.strip() for o in container.settings.cors_origins.split(",") if o.strip()],
        allow_methods=["*"], allow_headers=["*"],
    )
    register_error_handlers(app)
    for r in (auth.router, repositories.router, stats.router, admin.router):
        app.include_router(r)

    @app.get("/health", tags=["system"])
    def health():
        return {"status": "ok"}

    return app


app = create_app()
