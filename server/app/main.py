from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings, reset_settings_cache
from .db import init_app_tables
from .routers import auth, communities, counters


@asynccontextmanager
async def lifespan(_app: FastAPI):
    reset_settings_cache()
    init_app_tables()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name, lifespan=lifespan
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    v1 = "/v1"
    app.include_router(auth.router, prefix=v1)
    app.include_router(communities.router, prefix=v1)
    app.include_router(counters.router, prefix=v1)

    @app.get("/healthz")
    def healthz() -> dict[str, str]:
        return {"status": "ok"}

    if settings.dev_mode:

        @app.get("/v1/dev/whoami")
        def whoami() -> dict[str, str]:
            return {"mode": "dev", "hint": "Connect Flutter dev base URL to this host"}

    return app


app = create_app()
