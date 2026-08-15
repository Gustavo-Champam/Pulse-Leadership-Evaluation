from __future__ import annotations

import os
import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.database import connect, init_db
from app.service import get_questions


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("PULSE_DB_PATH", str(tmp_path / "test.db"))
    with TestClient(app) as test_client:
        yield test_client


def payload(
    evaluator_id: int,
    evaluatee_id: int,
    score: int = 3,
    cycle: str = "2026-W33",
) -> dict:
    return {
        "evaluator_id": evaluator_id,
        "evaluatee_id": evaluatee_id,
        "cycle": cycle,
        "responses": [
            {"question_id": question_id, "score": score}
            for question_id in range(1, 7)
        ],
    }


def test_team_contains_only_direct_and_indirect_descendants(client: TestClient):
    response = client.get("/api/leaders/4/team", params={"cycle": "2026-W33"})
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 4
    assert {member["id"] for member in body["members"]} == {8, 10, 11, 12}
    assert next(member for member in body["members"] if member["id"] == 8)["relationship"] == "Direto"
    assert next(member for member in body["members"] if member["id"] == 10)["relationship"] == "Indireto"


def test_leader_cannot_evaluate_outside_hierarchy(client: TestClient):
    response = client.post("/api/evaluations", json=payload(4, 7))
    assert response.status_code == 403


def test_weekly_submission_is_complete_and_immutable(client: TestClient):
    created = client.post("/api/evaluations", json=payload(4, 8, 4))
    assert created.status_code == 201
    assert created.json()["weighted_score"] == 4
    assert len(created.json()["responses"]) == 6

    duplicate = client.post("/api/evaluations", json=payload(4, 8, 2))
    assert duplicate.status_code == 409

    connection = sqlite3.connect(os.environ["PULSE_DB_PATH"])
    with pytest.raises(sqlite3.IntegrityError, match="immutable"):
        connection.execute("UPDATE evaluation SET weighted_score = 1 WHERE id = 1")
    connection.close()


def test_highest_leadership_evaluation_is_effective(client: TestClient):
    assert client.post("/api/evaluations", json=payload(4, 8, 2)).status_code == 201
    assert client.post("/api/evaluations", json=payload(2, 8, 3)).status_code == 201
    assert client.post("/api/evaluations", json=payload(1, 8, 4)).status_code == 201

    team = client.get("/api/leaders/4/team", params={"cycle": "2026-W33"}).json()
    henry = next(member for member in team["members"] if member["id"] == 8)
    assert henry["effective_evaluator_name"] == "Alice Hartman"
    assert henry["effective_weighted_score"] == 4


def test_team_includes_latest_evaluation_outside_selected_cycle(client: TestClient):
    older = payload(1, 8, 4, cycle="2026-W32")
    latest = payload(4, 8, 2, cycle="2026-W33")
    assert client.post("/api/evaluations", json=older).status_code == 201
    assert client.post("/api/evaluations", json=latest).status_code == 201

    team = client.get("/api/leaders/4/team", params={"cycle": "2026-W34"}).json()
    henry = next(member for member in team["members"] if member["id"] == 8)

    assert henry["effective_evaluation_id"] is None
    assert henry["latest_cycle"] == "2026-W33"
    assert henry["latest_evaluator_name"] == "David Okafor"
    assert henry["latest_weighted_score"] == 2


def test_employee_cannot_view_own_evaluation(client: TestClient):
    created = client.post("/api/evaluations", json=payload(4, 8)).json()
    forbidden = client.get(f"/api/evaluations/{created['id']}", params={"viewer_id": 8})
    assert forbidden.status_code == 403


def test_all_questions_are_required_exactly_once(client: TestClient):
    invalid = payload(4, 8)
    invalid["responses"] = invalid["responses"][:-1]
    response = client.post("/api/evaluations", json=invalid)
    assert response.status_code == 422


def test_request_scoped_connection_supports_fastapi_thread_handoff(tmp_path):
    database_file = tmp_path / "thread-handoff.db"
    init_db(database_file)
    connection = connect(database_file)
    with ThreadPoolExecutor(max_workers=1) as executor:
        questions = executor.submit(get_questions, connection).result()
    connection.close()
    assert len(questions) == 6


def test_request_id_is_preserved_for_traceability(client: TestClient):
    response = client.get("/api/health", headers={"x-request-id": "case-test-123"})
    assert response.status_code == 200
    assert response.headers["x-request-id"] == "case-test-123"
