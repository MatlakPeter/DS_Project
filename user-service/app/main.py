import logging
from fastapi import Depends, FastAPI
from fastapi.security import HTTPBearer
from app.database import engine, Base
from app import models
from app.controllers import router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

Base.metadata.create_all(bind=engine)

security = HTTPBearer(auto_error=False)

app = FastAPI(
    title="User Management Microservice",
    docs_url="/api/users/docs",
    openapi_url="/api/users/openapi.json",
    dependencies=[Depends(security)]
)

app.include_router(router)
