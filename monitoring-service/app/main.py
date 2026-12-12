import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.security import HTTPBearer

from app import models
from app.consumer import SensorDataConsumer
from app.controllers import router
from app.database import Base, engine
from app.sync_consumer import DeviceSyncConsumer

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

Base.metadata.create_all(bind=engine)

sensor_consumer = SensorDataConsumer()
sync_consumer = DeviceSyncConsumer()


@asynccontextmanager
async def lifespan(app: FastAPI):
    sensor_consumer.start()
    sync_consumer.start()
    yield
    sync_consumer.stop()
    sensor_consumer.stop()


security = HTTPBearer(auto_error=False)

app = FastAPI(
    title="Monitoring Microservice",
    docs_url="/api/monitoring/docs",
    openapi_url="/api/monitoring/openapi.json",
    dependencies=[Depends(security)],
    lifespan=lifespan,
)

app.include_router(router)
