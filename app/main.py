"""
FastAPI application entrypoint.

Creates the app, wires up the lifespan (Redis connect / disconnect),
and registers route modules.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import redis_client
from app.routes import inventory as inventory_routes
from app.utils.logger import logger


@asynccontextmanager
async def lifespan(application: FastAPI):
    """Start up and shut down the Redis connection with the app."""
    await redis_client.init()
    logger.info("Redis connected")
    yield
    await redis_client.close()
    logger.info("Redis disconnected")


app = FastAPI(
    title="Flash Sale Inventory Tracker",
    description="High-throughput inventory system using Redis atomic operations",
    lifespan=lifespan,
)

app.include_router(inventory_routes.router)


if __name__ == "__main__":
    import uvicorn

    from app.config import APP_HOST, APP_PORT

    uvicorn.run("app.main:app", host=APP_HOST, port=APP_PORT, reload=True)
