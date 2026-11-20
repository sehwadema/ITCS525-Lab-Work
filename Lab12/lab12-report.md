# Lab 12: ORM Code Review Report

- Name: Tshewang Dema
- Student ID: 6938941
- Coding agent used: OpenAI Codex

## Code Review

### 1. Table Models and API Schemas

Which classes are database tables, and which are API schemas?

[app/models.py](app/models.py) defines two SQLModel table classes. `CalculationSession` maps to `calculationsession` and records when a group of calculations started and ended. `CalculatorLog` maps to `calculatorlog` and stores the expression, JSON result, UTC timestamp, and session ID.

[app/schemas.py](app/schemas.py) defines the Pydantic API schemas. `BaseExpression` supplies the string `expr` field, `ExpressionIn` is the request body for `POST /calculate`, and `ExpressionOut` adds `result` and `timestamp` for each entry returned by `GET /history`.

### 2. Keys and Relationships

Where are the primary key, foreign key, and relationship defined?

In [app/models.py](app/models.py), `CalculationSession.id` and `CalculatorLog.id` are their tables' primary keys. The non-null `CalculatorLog.session_id` references `calculationsession.id` with `ON DELETE CASCADE`. The one-to-many relationship pairs `CalculationSession.logs` with `CalculatorLog.session` through matching `back_populates` values. The parent relationship uses `passive_deletes="all"` so the database handles child deletion.

### 3. Database Operations

Where does each endpoint read, insert, or delete records?

| Operation | Code reference | Database behavior |
| --- | --- | --- |
| Create and update through `POST /calculate` | [app/routers/calculator.py](app/routers/calculator.py), `calculate()` and `utc_now()` | Evaluates the expression before modifying the database. Successful calculations are saved to an existing session if the gap is 10 seconds or less; otherwise, a new session is created. Related database changes are committed together. |
| Read through `GET /history` | [app/routers/history.py](app/routers/history.py), `read_history()` | Selects logs by ascending timestamp and ID, applies the requested limit clamped to 0–1,000, and returns `ExpressionOut` entries with UTC timestamps. |
| Delete through `DELETE /history` | [app/routers/history.py](app/routers/history.py), `clear_history()` | Deletes the session rows in one statement and commits. The foreign key cascades deletion to the logs. |
| Connectivity through `GET /test-db` | [app/main.py](app/main.py), `test_db()` | Executes `SELECT 1` to check the connection. |

At startup, `lifespan()` creates missing tables. `get_engine()` reads PostgreSQL connection settings from environment variables, and `get_session()` supplies a request-scoped SQLModel session. [app/main.py](app/main.py) · [app/database.py](app/database.py)

## One Review Finding

Describe one correction you requested OR one design choice you independently
verified. You do not need to invent a defect.

- Finding: The clear-history endpoint delegates deletion of child logs to the database.
- Correction made or reason for accepting the design: The endpoint deletes only parent rows. The same database constraint removes the associated logs whenever a parent is deleted, including when deletion occurs outside the API.
- Code or test evidence: `clear_history()` issues `delete(CalculationSession)`. The automated cascade test started with two sessions and three logs and asserted that both tables were empty after the request. A separate read-only query of `pg_constraint` in the running Compose database returned the constraint shown below. [app/routers/history.py](app/routers/history.py) · [tests/test_calculator.py](tests/test_calculator.py)

```text
calculatorlog_session_id_fkey | FOREIGN KEY (session_id) REFERENCES calculationsession(id) ON DELETE CASCADE
```

## Verification

Codex ran `uv run --locked --cache-dir /tmp/itcs525-lab12-uv-cache pytest -vv`. The result was **17 passed, 1 warning in 0.16s**. The warning was Starlette's deprecation warning for using `httpx` with `TestClient`. The tests use isolated SQLite databases with foreign keys enabled. The manual Swagger observations and direct PostgreSQL query are recorded separately below. [tests/conftest.py](tests/conftest.py)

### 1. Calculations Within 10 Seconds
Expected: the same session ID.

The 9-second test passed. It verified that the third calculation reused the session of the latest log, even though more than 10 seconds had elapsed since the first log. It also checked that the session remained open. [tests/test_calculator.py](tests/test_calculator.py)

```text
tests/test_calculator.py::test_session_gap[9] PASSED
```

### 2. Gap Longer Than 10 Seconds
Expected: a new session ID.

The 11-second test passed. It verified that the new log used a different session ID, that the previous session ended at its last log's timestamp, and that the new session started at the new log's timestamp. [tests/test_calculator.py](tests/test_calculator.py)

```text
tests/test_calculator.py::test_session_gap[11] PASSED
```

### 3. Exactly 10 Seconds Apart
Expected: the same session ID, verified by an automated test.

The 10-second test passed. The test replaces `utc_now()` with a fixed clock and verifies that a gap of exactly 10 seconds reuses the latest log's session ID and leaves `ended_at` empty. [tests/test_calculator.py](tests/test_calculator.py)

```text
tests/test_calculator.py::test_session_gap[10] PASSED
```

The invalid-input tests also passed. `1/0` and `1+` returned HTTP 200 with `ok: false`. Missing, null, and numeric expressions returned HTTP 422. The database test advanced the clock by 30 seconds before submitting invalid requests and confirmed that exactly one session and one log remained and that the existing session was still open. [tests/test_calculator.py](tests/test_calculator.py)

```text
tests/test_calculator.py::test_failed_calculation_does_not_add_history PASSED
tests/test_calculator.py::test_invalid_request_body PASSED
tests/test_calculator.py::test_invalid_input_leaves_both_tables_unchanged PASSED
```

### 4. Backend Restart
Expected: history remains when the database volume is preserved.

**Manual Verification using Swagger:** I submitted `30/4` through `POST /calculate`, which returned HTTP 200 with a result of `7.5`. The calculation appeared in `GET /history` with its UTC timestamp. After restarting the backend using `docker compose restart backend`, I checked `GET /history` again and confirmed that the calculation was still stored.


**Supporting output from GET /history (after backend restart):**

```json
[
  {
    "expr": "30/4",
    "result": 7.5,
    "timestamp": "2026-11-20T10:13:38.594096+00:00"
  }
]
```


### 5. Clear History
Expected: both session and log tables are empty.

**Manual Verification using Swagger:** I executed `DELETE /history` and then checked `GET /history`. The response returned HTTP 200 with an empty array `[]`, confirming that the calculation history had been cleared.

**Direct PostgreSQL Verification:** Codex executed a read-only SQL query against the PostgreSQL database after I cleared the history. The query confirmed that both tables were empty, with 0 calculation sessions and 0 calculator logs.

```sql
SELECT (SELECT count(*) FROM calculationsession) AS calculation_sessions,
       (SELECT count(*) FROM calculatorlog) AS calculator_logs;
```

```text
 calculation_sessions | calculator_logs
----------------------+-----------------
                    0 |               0
(1 row)
```

**Automated verification.** The isolated test populated both tables before calling the delete endpoint and then checked that both were empty. [tests/test_calculator.py](tests/test_calculator.py)

```text
tests/test_calculator.py::test_clear_history_cascades_to_logs PASSED
```
