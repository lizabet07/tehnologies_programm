import os
from asyncio import Lock
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI

from labs.lab4.persistent_game import PersistentGameFacade
from labs.lab7.database import open_database
from labs.lab7.repository import SqlAlchemyHeroRepository

from .api_error import ApiError
from .controllers import catalog, gameplay, heroes
from .handlers import register_handlers
from .service import GameApiService


def create_app(save_file: Path | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        storage = "file" if save_file is not None else os.getenv("GAME_STORAGE", "orm")
        if storage == "file":
            path = save_file or Path(os.getenv("GAME_SAVE_FILE", "saves/api-heroes.json"))
            app.state.game = GameApiService(PersistentGameFacade(path))
            yield
        elif storage == "orm":
            url = os.getenv("GAME_DATABASE_URL", "sqlite:///heroes.sqlite")
            engine = open_database(url, echo=os.getenv("GAME_SQL_ECHO") == "1")
            try:
                game = PersistentGameFacade(
                    repository_factory=lambda catalog: SqlAlchemyHeroRepository(engine, catalog)
                )
                app.state.game = GameApiService(game)
                yield
            finally:
                engine.dispose()
        else:
            raise ValueError(f"Unknown GAME_STORAGE: {storage}")

    app = FastAPI(
        lifespan=lifespan,
        title="API игры", version="1.0", openapi_url="/openapi", docs_url="/docs",
        swagger_ui_parameters={"tryItOutEnabled": True},
        responses={
            "4XX": {"model": ApiError, "description": "Ошибка запроса"},
            400: {"model": ApiError, "description": "Некорректный запрос"},
            500: {"model": ApiError, "description": "Внутренняя ошибка сервера"},
        },
    )
    app.state.game_lock = Lock()
    app.include_router(catalog.router)
    app.include_router(heroes.router)
    app.include_router(gameplay.router)
    register_handlers(app)
    return app


app = create_app()
