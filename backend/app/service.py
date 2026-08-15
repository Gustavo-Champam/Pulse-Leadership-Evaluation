from __future__ import annotations

import sqlite3
from datetime import UTC, date, datetime

from fastapi import HTTPException, status

from .schemas import EvaluationCreate


def current_cycle() -> str:
    year, week, _ = date.today().isocalendar()
    return f"{year}-W{week:02d}"


def parse_cycle(value: str) -> tuple[int, int]:
    try:
        year_text, week_text = value.split("-W", 1)
        year, week = int(year_text), int(week_text)
        date.fromisocalendar(year, week, 1)
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=422, detail="Ciclo inválido. Use o formato ISO YYYY-Www.") from exc
    return year, week


def employee_or_404(connection: sqlite3.Connection, employee_id: int) -> sqlite3.Row:
    employee = connection.execute(
        "SELECT id, name, email, position_name FROM employee WHERE id = ?", (employee_id,)
    ).fetchone()
    if employee is None:
        raise HTTPException(status_code=404, detail="Funcionário não encontrado.")
    return employee


def is_descendant(connection: sqlite3.Connection, leader_id: int, employee_id: int) -> bool:
    row = connection.execute(
        """
        WITH RECURSIVE descendants(id, path) AS (
            SELECT lead_id, printf(',%d,%d,', leader_id, lead_id)
            FROM leader_lead WHERE leader_id = ?
            UNION ALL
            SELECT ll.lead_id, d.path || printf('%d,', ll.lead_id)
            FROM leader_lead ll
            JOIN descendants d ON ll.leader_id = d.id
            WHERE instr(d.path, printf(',%d,', ll.lead_id)) = 0
        )
        SELECT 1 FROM descendants WHERE id = ? LIMIT 1
        """,
        (leader_id, employee_id),
    ).fetchone()
    return row is not None


def ensure_view_permission(connection: sqlite3.Connection, viewer_id: int, employee_id: int) -> None:
    employee_or_404(connection, viewer_id)
    employee_or_404(connection, employee_id)
    if viewer_id == employee_id or not is_descendant(connection, viewer_id, employee_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Avaliações só podem ser vistas por líderes da hierarquia do avaliado.",
        )


def get_leaders(connection: sqlite3.Connection) -> list[dict]:
    rows = connection.execute(
        """
        WITH RECURSIVE closure(leader_id, lead_id, path) AS (
            SELECT leader_id, lead_id, printf(',%d,%d,', leader_id, lead_id)
            FROM leader_lead
            UNION ALL
            SELECT c.leader_id, ll.lead_id, c.path || printf('%d,', ll.lead_id)
            FROM closure c
            JOIN leader_lead ll ON ll.leader_id = c.lead_id
            WHERE instr(c.path, printf(',%d,', ll.lead_id)) = 0
        )
        SELECT e.id, e.name, e.email, e.position_name,
               COUNT(DISTINCT closure.lead_id) AS descendant_count
        FROM employee e
        JOIN closure ON closure.leader_id = e.id
        GROUP BY e.id, e.name, e.email, e.position_name
        ORDER BY e.id
        """
    ).fetchall()
    return [dict(row) for row in rows]


def get_questions(connection: sqlite3.Connection) -> list[dict]:
    return [
        dict(row)
        for row in connection.execute(
            "SELECT id, text, weight, display_order FROM question ORDER BY display_order"
        ).fetchall()
    ]


def get_team(connection: sqlite3.Connection, leader_id: int, cycle: str) -> dict:
    leader = dict(employee_or_404(connection, leader_id))
    year, week = parse_cycle(cycle)
    rows = connection.execute(
        """
        WITH RECURSIVE
        descendants(id, depth, path) AS (
            SELECT lead_id, 1, printf(',%d,%d,', :leader_id, lead_id)
            FROM leader_lead WHERE leader_id = :leader_id
            UNION ALL
            SELECT ll.lead_id, d.depth + 1, d.path || printf('%d,', ll.lead_id)
            FROM leader_lead ll
            JOIN descendants d ON ll.leader_id = d.id
            WHERE instr(d.path, printf(',%d,', ll.lead_id)) = 0
        ),
        unique_descendants AS (
            SELECT id, MIN(depth) AS depth FROM descendants GROUP BY id
        ),
        org_levels(id, level, path) AS (
            SELECT e.id, 0, printf(',%d,', e.id)
            FROM employee e
            WHERE NOT EXISTS (SELECT 1 FROM leader_lead ll WHERE ll.lead_id = e.id)
            UNION ALL
            SELECT ll.lead_id, ol.level + 1, ol.path || printf('%d,', ll.lead_id)
            FROM org_levels ol
            JOIN leader_lead ll ON ll.leader_id = ol.id
            WHERE instr(ol.path, printf(',%d,', ll.lead_id)) = 0
        ),
        min_levels AS (
            SELECT id, MIN(level) AS level FROM org_levels GROUP BY id
        ),
        ranked_evaluations AS (
            SELECT ev.*,
                   ROW_NUMBER() OVER (
                     PARTITION BY ev.evaluatee_id
                     ORDER BY COALESCE(ml.level, 999) ASC, ev.submitted_at DESC, ev.id DESC
                   ) AS hierarchy_rank
            FROM evaluation ev
            LEFT JOIN min_levels ml ON ml.id = ev.evaluator_id
            WHERE ev.cycle_year = :year AND ev.cycle_week = :week
        ),
        ranked_latest_evaluations AS (
            SELECT ev.*,
                   ROW_NUMBER() OVER (
                     PARTITION BY ev.evaluatee_id
                     ORDER BY ev.cycle_year DESC, ev.cycle_week DESC,
                              COALESCE(ml.level, 999) ASC,
                              ev.submitted_at DESC, ev.id DESC
                   ) AS latest_rank
            FROM evaluation ev
            LEFT JOIN min_levels ml ON ml.id = ev.evaluator_id
        )
        SELECT e.id, e.name, e.email, e.position_name, ud.depth,
               own.id AS own_evaluation_id,
               effective.id AS effective_evaluation_id,
               evaluator.name AS effective_evaluator_name,
               effective.weighted_score AS effective_weighted_score,
               latest.id AS latest_evaluation_id,
               latest_evaluator.name AS latest_evaluator_name,
               latest.weighted_score AS latest_weighted_score,
               latest.cycle_year AS latest_cycle_year,
               latest.cycle_week AS latest_cycle_week
        FROM unique_descendants ud
        JOIN employee e ON e.id = ud.id
        LEFT JOIN evaluation own
          ON own.evaluator_id = :leader_id AND own.evaluatee_id = e.id
         AND own.cycle_year = :year AND own.cycle_week = :week
        LEFT JOIN ranked_evaluations effective
          ON effective.evaluatee_id = e.id AND effective.hierarchy_rank = 1
        LEFT JOIN employee evaluator ON evaluator.id = effective.evaluator_id
        LEFT JOIN ranked_latest_evaluations latest
          ON latest.evaluatee_id = e.id AND latest.latest_rank = 1
        LEFT JOIN employee latest_evaluator ON latest_evaluator.id = latest.evaluator_id
        ORDER BY ud.depth, e.name
        """,
        {"leader_id": leader_id, "year": year, "week": week},
    ).fetchall()
    members = []
    completed = 0
    for row in rows:
        member = dict(row)
        latest_year = member.pop("latest_cycle_year")
        latest_week = member.pop("latest_cycle_week")
        member["latest_cycle"] = (
            f"{latest_year}-W{latest_week:02d}" if latest_year is not None else None
        )
        member["relationship"] = "Direto" if member["depth"] == 1 else "Indireto"
        member["can_evaluate"] = member["own_evaluation_id"] is None
        completed += int(not member["can_evaluate"])
        members.append(member)
    return {
        "leader": leader,
        "cycle": cycle,
        "total": len(members),
        "completed_by_leader": completed,
        "members": members,
    }


def create_evaluation(connection: sqlite3.Connection, payload: EvaluationCreate) -> dict:
    employee_or_404(connection, payload.evaluator_id)
    employee_or_404(connection, payload.evaluatee_id)
    if not is_descendant(connection, payload.evaluator_id, payload.evaluatee_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="O avaliado não pertence à hierarquia desta liderança.",
        )
    year, week = parse_cycle(payload.cycle)
    questions = connection.execute("SELECT id, weight FROM question ORDER BY id").fetchall()
    expected_ids = {row["id"] for row in questions}
    received_ids = [response.question_id for response in payload.responses]
    if set(received_ids) != expected_ids or len(received_ids) != len(expected_ids):
        raise HTTPException(status_code=422, detail="Responda cada pergunta exatamente uma vez.")
    weights = {row["id"]: row["weight"] for row in questions}
    weighted_score = round(
        sum(response.score * weights[response.question_id] for response in payload.responses) / 100,
        2,
    )
    submitted_at = datetime.now(UTC).isoformat()
    try:
        connection.execute("BEGIN IMMEDIATE")
        cursor = connection.execute(
            """
            INSERT INTO evaluation
              (evaluator_id, evaluatee_id, cycle_year, cycle_week, weighted_score, submitted_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                payload.evaluator_id,
                payload.evaluatee_id,
                year,
                week,
                weighted_score,
                submitted_at,
            ),
        )
        evaluation_id = cursor.lastrowid
        connection.executemany(
            "INSERT INTO evaluation_response (evaluation_id, question_id, score) VALUES (?, ?, ?)",
            [(evaluation_id, response.question_id, response.score) for response in payload.responses],
        )
        connection.execute("COMMIT")
    except sqlite3.IntegrityError as exc:
        connection.execute("ROLLBACK")
        if "UNIQUE constraint failed" in str(exc):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Esta liderança já enviou a avaliação deste funcionário nesta semana.",
            ) from exc
        raise HTTPException(status_code=422, detail="Não foi possível salvar a avaliação.") from exc
    return get_evaluation(connection, int(evaluation_id))


def get_evaluation(connection: sqlite3.Connection, evaluation_id: int) -> dict:
    row = connection.execute(
        """
        SELECT ev.id, ev.evaluator_id, evaluator.name AS evaluator_name,
               ev.evaluatee_id, evaluatee.name AS evaluatee_name,
               ev.cycle_year, ev.cycle_week, ev.weighted_score, ev.submitted_at
        FROM evaluation ev
        JOIN employee evaluator ON evaluator.id = ev.evaluator_id
        JOIN employee evaluatee ON evaluatee.id = ev.evaluatee_id
        WHERE ev.id = ?
        """,
        (evaluation_id,),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Avaliação não encontrada.")
    result = dict(row)
    result["cycle"] = f"{result.pop('cycle_year')}-W{result.pop('cycle_week'):02d}"
    result["responses"] = [
        dict(response)
        for response in connection.execute(
            """
            SELECT r.question_id, q.text AS question, q.weight, r.score
            FROM evaluation_response r
            JOIN question q ON q.id = r.question_id
            WHERE r.evaluation_id = ?
            ORDER BY q.display_order
            """,
            (evaluation_id,),
        ).fetchall()
    ]
    return result


def get_history(connection: sqlite3.Connection, viewer_id: int, employee_id: int) -> list[dict]:
    ensure_view_permission(connection, viewer_id, employee_id)
    rows = connection.execute(
        """
        WITH RECURSIVE
        org_levels(id, level, path) AS (
            SELECT e.id, 0, printf(',%d,', e.id)
            FROM employee e
            WHERE NOT EXISTS (SELECT 1 FROM leader_lead ll WHERE ll.lead_id = e.id)
            UNION ALL
            SELECT ll.lead_id, ol.level + 1, ol.path || printf('%d,', ll.lead_id)
            FROM org_levels ol JOIN leader_lead ll ON ll.leader_id = ol.id
            WHERE instr(ol.path, printf(',%d,', ll.lead_id)) = 0
        ),
        min_levels AS (SELECT id, MIN(level) AS level FROM org_levels GROUP BY id),
        ranked AS (
            SELECT ev.*, evaluator.name AS evaluator_name,
                   ROW_NUMBER() OVER (
                     PARTITION BY ev.cycle_year, ev.cycle_week
                     ORDER BY COALESCE(ml.level, 999) ASC, ev.submitted_at DESC, ev.id DESC
                   ) AS hierarchy_rank
            FROM evaluation ev
            JOIN employee evaluator ON evaluator.id = ev.evaluator_id
            LEFT JOIN min_levels ml ON ml.id = ev.evaluator_id
            WHERE ev.evaluatee_id = ?
        )
        SELECT id, evaluator_id, evaluator_name, cycle_year, cycle_week,
               weighted_score, submitted_at
        FROM ranked WHERE hierarchy_rank = 1
        ORDER BY cycle_year DESC, cycle_week DESC
        """,
        (employee_id,),
    ).fetchall()
    history = []
    for row in rows:
        item = dict(row)
        item["cycle"] = f"{item.pop('cycle_year')}-W{item.pop('cycle_week'):02d}"
        history.append(item)
    return history
