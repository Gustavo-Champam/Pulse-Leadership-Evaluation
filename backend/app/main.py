from __future__ import annotations

import json
import logging
import sqlite3
import time
import uuid
from collections.abc import Generator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Query, Request, status
from fastapi.middleware.cors import CORSMiddleware

from .database import connect, init_db
from .schemas import (
    EvaluationCreate,
    EvaluationDetail,
    EvaluationSummary,
    HealthResponse,
    Leader,
    Question,
    TeamResponse,
)
from .service import (
    create_evaluation,
    current_cycle,
    ensure_view_permission,
    get_evaluation,
    get_history,
    get_leaders,
    get_questions,
    get_team,
)


logger = logging.getLogger("pulse.api")
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler)
logger.setLevel(logging.INFO)
logger.propagate = False


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Pulse Evaluation API",
    version="1.0.0",
    description="API de avaliações semanais com autorização baseada na hierarquia organizacional.",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.middleware("http")
async def structured_request_log(request: Request, call_next):
    request_id = request.headers.get("x-request-id") or uuid.uuid4().hex
    started_at = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception as error:
        logger.error(
            json.dumps(
                {
                    "event": "http_request",
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "status": 500,
                    "duration_ms": round((time.perf_counter() - started_at) * 1000, 2),
                    "error_type": type(error).__name__,
                },
                ensure_ascii=False,
            )
        )
        raise
    response.headers["x-request-id"] = request_id
    logger.info(
        json.dumps(
            {
                "event": "http_request",
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
                "duration_ms": round((time.perf_counter() - started_at) * 1000, 2),
            },
            ensure_ascii=False,
        )
    )
    return response


def database() -> Generator[sqlite3.Connection, None, None]:
    connection = connect()
    try:
        yield connection
    finally:
        connection.close()


@app.get("/api/health", response_model=HealthResponse, tags=["Operação"])
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/leaders", response_model=list[Leader], tags=["Liderança"])
def leaders(connection: sqlite3.Connection = Depends(database)) -> list[dict]:
    return get_leaders(connection)


@app.get("/api/questions", response_model=list[Question], tags=["Avaliações"])
def questions(connection: sqlite3.Connection = Depends(database)) -> list[dict]:
    return get_questions(connection)


@app.get("/api/leaders/{leader_id}/team", response_model=TeamResponse, tags=["Liderança"])
def team(
    leader_id: int,
    cycle: str = Query(default_factory=current_cycle),
    connection: sqlite3.Connection = Depends(database),
) -> dict:
    return get_team(connection, leader_id, cycle)


@app.post(
    "/api/evaluations",
    response_model=EvaluationDetail,
    status_code=status.HTTP_201_CREATED,
    tags=["Avaliações"],
)
def submit_evaluation(
    payload: EvaluationCreate,
    connection: sqlite3.Connection = Depends(database),
) -> dict:
    return create_evaluation(connection, payload)


@app.get("/api/evaluations/{evaluation_id}", response_model=EvaluationDetail, tags=["Avaliações"])
def evaluation(
    evaluation_id: int,
    viewer_id: int,
    connection: sqlite3.Connection = Depends(database),
) -> dict:
    result = get_evaluation(connection, evaluation_id)
    ensure_view_permission(connection, viewer_id, result["evaluatee_id"])
    return result


@app.get(
    "/api/employees/{employee_id}/evaluations",
    response_model=list[EvaluationSummary],
    tags=["Avaliações"],
)
def evaluation_history(
    employee_id: int,
    viewer_id: int,
    connection: sqlite3.Connection = Depends(database),
) -> list[dict]:
    return get_history(connection, viewer_id, employee_id)
