import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.security import HTTPBearer

from app import models
from app.controllers import router
from app.database import Base, engine
from app.rabbitmq import UserSyncConsumer

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

Base.metadata.create_all(bind=engine)

user_sync_consumer = UserSyncConsumer()


@asynccontextmanager
async def lifespan(app: FastAPI):
    user_sync_consumer.start()
    yield
    user_sync_consumer.stop()


security = HTTPBearer(auto_error=False)

app = FastAPI(
    title="Device Management Microservice",
    docs_url="/api/devices/docs",
    openapi_url="/api/devices/openapi.json",
    dependencies=[Depends(security)], # Injects the "Authorize" button globally
    lifespan=lifespan,
)

app.include_router(router)
