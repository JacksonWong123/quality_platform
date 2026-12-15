from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from sut.bugs import BugContext, parse_bugs
from sut.config import Settings
from sut.db import Base
from sut.errors import install_error_handlers
from sut.routers import accounts, auth, health, orders


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    url = make_url(settings.database_url)
    # MySQL 8 requests an RSA key on the first caching_sha2_password login.
    # Apply the demo default only to a plain loopback or Compose connection.
    connect_args = {}
    if url.host in {"127.0.0.1", "localhost", "::1", "mysql"} and not url.query:
        connect_args["allow_public_key_retrieval"] = True
    engine = create_async_engine(url, pool_pre_ping=True, connect_args=connect_args)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        try:
            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
            yield
        finally:
            await engine.dispose()

    app = FastAPI(
        title="Shop API", lifespan=lifespan, openapi_tags=[{"name": "account"}, {"name": "order"}]
    )
    app.add_middleware(BugContext)
    app.state.pbkdf2_iterations = settings.pbkdf2_iterations
    app.state.bugs = parse_bugs(settings.bugs)
    app.state.engine = engine
    app.state.sessions = async_sessionmaker(engine, expire_on_commit=False)
    install_error_handlers(app)
    app.include_router(health.router)
    app.include_router(accounts.router)
    app.include_router(auth.router)
    app.include_router(orders.router)
    return app


app = create_app()
