# Lab 12: Calculator ORM

This is the starting code for [ITCS525 Lab 12: Implement ORM in Backend APIs](https://app.notion.com/p/236dd5f44b7f80258adacc5cd3a76326).
The FastAPI calculator stores successful calculations in PostgreSQL using SQLModel.
The application creates the tables at startup. History is returned in ascending
timestamp and ID order, and the PostgreSQL volume preserves it across backend restarts.

## Run with Docker Compose

Prerequisite: Docker with Compose (for example, Docker Desktop).

```bash
cp .env.example .env
# Edit .env and replace POSTGRES_PASSWORD with a local development password.
docker compose up --build -d
```

Open http://localhost:8000/docs for the interactive API. If port 8000 is in use,
change `API_PORT` in `.env` and adjust the URLs below.

```bash
curl http://localhost:8000/test-db
# Expected: {"db_result":1}
curl -X POST http://localhost:8000/calculate \
  -H 'Content-Type: application/json' -d '{"expr":"100 - 6%"}'
# Expected: {"ok":true,"expr":{"expr":"100 - 6%"},"result":94.0,"error":""}
curl http://localhost:8000/history
curl -X DELETE http://localhost:8000/history
```

The calculation request is `{"expr":"..."}`. Evaluation errors such as `1/0`
return HTTP 200 with `ok: false` and do not enter history. A missing or incorrectly
typed `expr` returns HTTP 422. `GET /history?limit=50` clamps the limit to 0–1,000.
Arithmetic, percentages, `×`, `÷`, `−`, `pi`, and `e` follow the existing backend.

Run the automated tests in the backend image:

```bash
docker compose exec backend pytest -q
```

After editing source files, run `docker compose up --build -d` again: the Dockerfile
copies code into the image rather than using a development bind mount.

Stop the services with `docker compose down`. The named `dbdata` volume remains.
`docker compose down -v` also deletes the database data; use it only for an
intentional reset. Changing PostgreSQL credentials in `.env` does not update an
already initialized database volume.

## Run tests without Docker

With Python 3.13 and [uv](https://docs.astral.sh/uv/):

```bash
uv sync --locked
uv run pytest -q
```

The tests use isolated SQLite databases with foreign-key enforcement enabled.
Running the application requires PostgreSQL. Compose supplies its database
environment automatically. If running Uvicorn on the host, export the PostgreSQL
environment variables and set `DB_HOST` and `DB_PORT` to a reachable database
service. The supplied Compose database has no published port.

## Where to work

| File | Purpose |
| --- | --- |
| `app/main.py` | FastAPI application, router registration, table initialization, database check |
| `app/schemas.py` | Existing Pydantic request and history response schemas |
| `app/dependencies.py` | Percentage expansion |
| `app/routers/calculator.py` | Evaluate expressions and persist successful results in sessions |
| `app/routers/history.py` | Read ordered history and clear sessions and their logs |
| `app/database.py` | PostgreSQL engine and per-request SQLModel session dependency |
| `app/models.py` | CalculationSession and CalculatorLog table models |
| `tests/test_calculator.py` | Calculator, validation, session and history regression tests |
| `compose.yaml` | Backend, healthy PostgreSQL service, persistent database volume |
| `lab12-report.md` | Student report to fill in after review and verification |

`uv.lock` pins dependencies; `requirements.txt` is exported from it for Docker.
After changing dependencies, run `uv lock` and regenerate it with
`uv export --frozen --no-hashes --no-emit-project -o requirements.txt`.
Keep `.env` local; share `.env.example` with placeholders instead.

## Session storage

The first successful calculation starts a session. A gap of 10 seconds or less
from the latest stored calculation reuses its session. A longer gap closes that
session at its last log's UTC timestamp and starts another. Those writes are
committed together with the new log. Deleting history removes every session and
its logs via the foreign key's cascade. Table initialization creates missing
tables at startup.

To check persistence manually, save a calculation, run
`docker compose restart backend`, and query history again.
