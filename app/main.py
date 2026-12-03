"""Create the FastAPI application and register shared middleware and routes."""

import logging
import uuid

from fastapi import FastAPI, Request

from app.routes import router

app = FastAPI(
    title="Network Route Optimization API",
    summary="Manage network topology and find minimum-latency routes.",
    description=(
        "Create directed network nodes and latency-weighted edges, query shortest routes, "
        "and inspect route history. Routing is calculated by pgRouting in PostgreSQL.\n\n"
        "Node names are case-sensitive. Every edge is directional; an edge from A to B "
        "does not create a reverse edge. Valid no-path queries are retained in history."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_tags=[
        {"name": "Health", "description": "Process liveness and database readiness."},
        {"name": "Nodes", "description": "Create, list, and delete network nodes."},
        {"name": "Edges", "description": "Create, list, and delete directed weighted edges."},
        {"name": "Routes", "description": "Find shortest routes and review query history."},
    ],
)
app.include_router(router)
logger = logging.getLogger(__name__)


@app.middleware("http")
async def request_id(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    logger.info(
        "request_id=%s method=%s path=%s status=%s",
        request_id,
        request.method,
        request.url.path,
        response.status_code,
    )
    return response
