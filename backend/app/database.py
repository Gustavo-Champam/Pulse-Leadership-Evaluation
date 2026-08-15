from __future__ import annotations

import os
import sqlite3
from pathlib import Path


DEFAULT_DB_PATH = Path(__file__).resolve().parents[1] / "data" / "pulse.db"

EMPLOYEES = [
    (1, "Alice Hartman", "alice.hartman@company.com", "CEO"),
    (2, "Bob Sinclair", "bob.sinclair@company.com", "CTO"),
    (3, "Carol Nguyen", "carol.nguyen@company.com", "CFO"),
    (4, "David Okafor", "david.okafor@company.com", "Engineering Manager"),
    (5, "Eva Müller", "eva.muller@company.com", "Engineering Manager"),
    (6, "Frank Rossi", "frank.rossi@company.com", "Product Manager"),
    (7, "Grace Kim", "grace.kim@company.com", "UX Designer"),
    (8, "Henry Patel", "henry.patel@company.com", "Senior Software Engineer"),
    (9, "Isabelle Dubois", "isabelle.dubois@company.com", "Senior Software Engineer"),
    (10, "James Watanabe", "james.watanabe@company.com", "Software Engineer"),
    (11, "Karen Oliveira", "karen.oliveira@company.com", "Software Engineer"),
    (12, "Liam Johansson", "liam.johansson@company.com", "Software Engineer"),
    (13, "Mia Fernandez", "mia.fernandez@company.com", "Data Engineer"),
    (14, "Noah Chukwu", "noah.chukwu@company.com", "Data Analyst"),
    (15, "Olivia Brooks", "olivia.brooks@company.com", "QA Engineer"),
    (16, "Paul Nakamura", "paul.nakamura@company.com", "QA Engineer"),
    (17, "Quinn Santos", "quinn.santos@company.com", "DevOps Engineer"),
    (18, "Rachel Ivanova", "rachel.ivanova@company.com", "Finance Analyst"),
    (19, "Samuel Osei", "samuel.osei@company.com", "Finance Analyst"),
    (20, "Tina Bergmann", "tina.bergmann@company.com", "HR Specialist"),
]

RELATIONSHIPS = [
    (1, 2), (1, 3), (1, 6), (1, 20),
    (2, 4), (2, 5), (2, 7), (2, 17), (2, 16),
    (4, 8), (4, 12), (8, 10), (8, 11),
    (5, 9), (5, 13), (5, 14),
    (3, 18), (3, 19), (6, 15),
]

QUESTIONS = [
    (1, "Entrega de Resultados", 25, 1),
    (2, "Execução e Qualidade do Trabalho", 20, 2),
    (3, "Capacidade de Aprendizado e Desenvolvimento", 20, 3),
    (4, "Resolução de Problemas e Pensamento Crítico", 15, 4),
    (5, "Colaboração, Influência e Liderança", 10, 5),
    (6, "Visão Estratégica e Potencial de Crescimento", 10, 6),
]

SCHEMA = """
CREATE TABLE IF NOT EXISTS employee (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    position_name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS leader_lead (
    leader_id INTEGER NOT NULL REFERENCES employee(id) ON DELETE CASCADE,
    lead_id INTEGER NOT NULL REFERENCES employee(id) ON DELETE CASCADE,
    PRIMARY KEY (leader_id, lead_id),
    CHECK (leader_id <> lead_id)
);

CREATE TABLE IF NOT EXISTS question (
    id INTEGER PRIMARY KEY,
    text TEXT NOT NULL UNIQUE,
    weight INTEGER NOT NULL CHECK (weight > 0),
    display_order INTEGER NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS evaluation (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    evaluator_id INTEGER NOT NULL REFERENCES employee(id),
    evaluatee_id INTEGER NOT NULL REFERENCES employee(id),
    cycle_year INTEGER NOT NULL,
    cycle_week INTEGER NOT NULL CHECK (cycle_week BETWEEN 1 AND 53),
    weighted_score REAL NOT NULL CHECK (weighted_score BETWEEN 1 AND 4),
    submitted_at TEXT NOT NULL,
    UNIQUE (evaluator_id, evaluatee_id, cycle_year, cycle_week),
    CHECK (evaluator_id <> evaluatee_id)
);

CREATE TABLE IF NOT EXISTS evaluation_response (
    evaluation_id INTEGER NOT NULL REFERENCES evaluation(id) ON DELETE CASCADE,
    question_id INTEGER NOT NULL REFERENCES question(id),
    score INTEGER NOT NULL CHECK (score BETWEEN 1 AND 4),
    PRIMARY KEY (evaluation_id, question_id)
);

CREATE INDEX IF NOT EXISTS idx_leader_lead_leader ON leader_lead(leader_id, lead_id);
CREATE INDEX IF NOT EXISTS idx_leader_lead_lead ON leader_lead(lead_id, leader_id);
CREATE INDEX IF NOT EXISTS idx_evaluation_evaluatee_cycle
    ON evaluation(evaluatee_id, cycle_year, cycle_week, evaluator_id);

CREATE TRIGGER IF NOT EXISTS evaluation_no_update
BEFORE UPDATE ON evaluation BEGIN
    SELECT RAISE(ABORT, 'submitted evaluations are immutable');
END;
CREATE TRIGGER IF NOT EXISTS evaluation_no_delete
BEFORE DELETE ON evaluation BEGIN
    SELECT RAISE(ABORT, 'submitted evaluations are immutable');
END;
CREATE TRIGGER IF NOT EXISTS response_no_update
BEFORE UPDATE ON evaluation_response BEGIN
    SELECT RAISE(ABORT, 'submitted responses are immutable');
END;
CREATE TRIGGER IF NOT EXISTS response_no_delete
BEFORE DELETE ON evaluation_response BEGIN
    SELECT RAISE(ABORT, 'submitted responses are immutable');
END;
"""


def database_path() -> Path:
    return Path(os.getenv("PULSE_DB_PATH", str(DEFAULT_DB_PATH))).resolve()


def connect(path: Path | None = None) -> sqlite3.Connection:
    target = path or database_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    # FastAPI may enter and exit a synchronous dependency on different worker
    # threads. The connection remains request-scoped, so cross-thread access is
    # safe here and still serialized by SQLite's own locking.
    connection = sqlite3.connect(
        target,
        timeout=5,
        isolation_level=None,
        check_same_thread=False,
    )
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 5000")
    return connection


def init_db(path: Path | None = None) -> None:
    with connect(path) as connection:
        connection.executescript(SCHEMA)
        connection.executemany(
            "INSERT OR IGNORE INTO employee (id, name, email, position_name) VALUES (?, ?, ?, ?)",
            EMPLOYEES,
        )
        connection.executemany(
            "INSERT OR IGNORE INTO leader_lead (leader_id, lead_id) VALUES (?, ?)",
            RELATIONSHIPS,
        )
        connection.executemany(
            "INSERT OR IGNORE INTO question (id, text, weight, display_order) VALUES (?, ?, ?, ?)",
            QUESTIONS,
        )
        connection.execute("PRAGMA optimize")
