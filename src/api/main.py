"""
See the NOTICE file distributed with this work for additional information
regarding copyright ownership.


Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at
http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
"""

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from prometheus_fastapi_instrumentator import Instrumentator
from sqlalchemy import text
from starlette.middleware.cors import CORSMiddleware

from api.resources.redis import close_redis_pool
from api.resources.routes import router
from api.config import API_PREFIX, ALLOWED_HOSTS, VERSION, PROJECT_NAME, DEBUG
from api.dependencies import Dependencies


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Async context manager for FastAPI lifespan events.
    Logs the PID of the worker at startup, and cleans up Redis on shutdown.
    - Code before yield runs on startup
    - Code after yield runs on shutdown
    """
    logger = logging.getLogger("uvicorn.worker")
    logger.info(f"Worker process started (PID: {os.getpid()})")
    yield
    await close_redis_pool()


def get_application() -> FastAPI:
    application = FastAPI(
        title=PROJECT_NAME, debug=DEBUG, version=VERSION, lifespan=lifespan
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=ALLOWED_HOSTS or ["*"],
        allow_credentials=True,
        allow_methods=["GET"],
        allow_headers=["*"],
    )

    application.include_router(router, prefix=API_PREFIX)

    @application.get("/readyz", include_in_schema=False)
    def readiness():
        """Accept traffic only when the metadata database can answer queries."""
        try:
            with Dependencies.meta_conn.connect() as connection:
                connection.execute(text("SELECT 1")).scalar_one()
        except Exception:
            return JSONResponse(status_code=503, content={"status": "not ready"})
        return {"status": "ready"}

    Instrumentator(excluded_handlers=["/metrics", "/readyz"]).instrument(
        application,
        latency_lowr_buckets=(
            0.01,
            0.025,
            0.05,
            0.1,
            0.25,
            0.5,
            1,
            1.25,
            1.5,
            1.75,
            2,
            2.5,
            5,
            10,
            30,
        ),
    ).expose(application, include_in_schema=False)

    return application


app = get_application()
