import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import models
from app.controllers import router
from app.database import Base, engine
from app.rabbitmq import AuthSyncConsumer

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

Base.metadata.create_all(bind=engine)

auth_sync_consumer = AuthSyncConsumer()


@asynccontextmanager
async def lifespan(app: FastAPI):
    auth_sync_consumer.start()
    yield
    auth_sync_consumer.stop()


app = FastAPI(
    title="Authorization Microservice",
    docs_url="/api/auth/docs",
    openapi_url="/api/auth/openapi.json",
    lifespan=lifespan,
)

app.include_router(router)
