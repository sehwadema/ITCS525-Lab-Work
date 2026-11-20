from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app import dependencies
from app.dependencies import expand_percent
from app.main import app
from app.models import CalculationSession, CalculatorLog
from app.routers import calculator

client = TestClient(app)

def test_basic_division():
    r = client.post("/calculate", json={"expr": "30/4"})
    assert r.status_code == 200
    data = r.json()
    assert data["ok"] is True
    assert abs(data["result"] - 7.5) < 1e-9

def test_percent_subtraction():
    r = client.post("/calculate", json={"expr": "100 - 6%"})
    assert r.status_code == 200
    data = r.json()
    assert data["ok"] is True
    assert abs(data["result"] - 94.0) < 1e-9

def test_standalone_percent():
    r = client.post("/calculate", json={"expr": "6%"})
    assert r.status_code == 200
    data = r.json()
    assert data["ok"] is True
    assert abs(data["result"] - 0.06) < 1e-9

def test_get_empty_history():
    r = client.delete("/history")
    assert r.status_code == 200
    data = r.json()
    assert data["ok"] is True
    assert data["cleared"] is True
    r = client.get("/history")
    assert r.status_code == 200
    data = r.json()
    assert len(data) == 0

def test_get_one_history():
    r = client.post("/calculate", json={"expr": "6%"})
    assert r.status_code == 200
    data = r.json()
    assert data["ok"] is True
    r = client.get("/history")
    assert r.status_code == 200
    h = r.json()
    assert len(h) == 1
    assert h[0]['expr'] == "6%"
    assert abs(h[0]['result'] - 0.06) < 1e-9

def test_get_three_history():
    r = client.delete("/history")
    assert r.status_code == 200
    for expr in ["6%", "100 - 6%", "30/4"]:
        r = client.post("/calculate", json={"expr": expr})
        assert r.status_code == 200
        data = r.json()
        assert data["ok"] is True

    r = client.get("/history")
    assert r.status_code == 200
    h = r.json()
    assert len(h) == 3
    for i, (expr, expected) in enumerate([("6%", 0.06), ("100 - 6%", 94.0), ("30/4", 7.5)]):
        assert h[i]['expr'] == expr
        assert abs(h[i]['result'] - expected) < 1e-9


def test_react_request_and_response_contract():
    response = client.post("/calculate", json={"expr": "7*8"})
    assert response.status_code == 200
    assert response.json() == {
        "ok": True, "expr": {"expr": "7*8"}, "result": 56, "error": ""
    }
    entry = client.get("/history").json()[0]
    assert entry["expr"] == "7*8"
    assert entry["result"] == 56
    assert datetime.fromisoformat(entry["timestamp"]).utcoffset() == timedelta(0)


def test_failed_calculation_does_not_add_history():
    client.post("/calculate", json={"expr": "1+2"})
    for expr in ["1/0", "1+"]:
        response = client.post("/calculate", json={"expr": expr})
        assert response.status_code == 200
        assert response.json()["ok"] is False
    assert len(client.get("/history").json()) == 1
    assert client.post("/calculate", json={"expr": "2+2"}).json()["result"] == 4


def test_history_breaks_timestamp_ties_by_id_and_clamps_limit(monkeypatch):
    monkeypatch.setattr(calculator, "utc_now", lambda: datetime(2026, 1, 1, tzinfo=timezone.utc))
    for expr in ["3+3", "2+2", "1+1"]:
        assert client.post("/calculate", json={"expr": expr}).json()["ok"] is True
    assert [row["result"] for row in client.get("/history").json()] == [6, 4, 2]
    assert [row["result"] for row in client.get("/history?limit=1").json()] == [6]
    assert client.get("/history?limit=-1").json() == []


def test_calculate_uses_expansion_dependency():
    app.dependency_overrides[expand_percent] = lambda: "10+20"
    response = client.post("/calculate", json={"expr": "5%"})
    assert response.json()["result"] == 30
    assert client.get("/history").json()[0]["expr"] == "5%"


def test_expansion_failure_does_not_reach_calculation(monkeypatch):
    class BrokenPattern:
        def search(self, expression):
            raise ValueError("Expansion failed")

    monkeypatch.setattr(dependencies, "_percent_pair", BrokenPattern())
    response = client.post("/calculate", json={"expr": "5%"})
    assert response.status_code == 400
    assert response.json() == {"detail": "Could not expand the expression."}
    assert client.get("/history").json() == []


def test_invalid_request_body():
    for body in [{}, {"expr": None}, {"expr": 123}]:
        assert client.post("/calculate", json=body).status_code == 422



@pytest.fixture
def clock(monkeypatch):
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)

    def set_elapsed(seconds):
        monkeypatch.setattr(
            calculator, "utc_now", lambda: start + timedelta(seconds=seconds)
        )

    set_elapsed(0)
    return set_elapsed


@pytest.mark.parametrize("gap", [9, 10, 11])
def test_session_gap(database_engine, clock, gap):
    for elapsed in (0, 8, 8 + gap):
        clock(elapsed)
        assert client.post("/calculate", json={"expr": "1+2"}).json()["ok"] is True

    with Session(database_engine) as db:
        logs = db.exec(select(CalculatorLog).order_by(CalculatorLog.id)).all()
        sessions = db.exec(
            select(CalculationSession).order_by(CalculationSession.id)
        ).all()
        first = sessions[0]
        assert first.started_at == logs[0].timestamp
        assert logs[0].session_id == logs[1].session_id == first.id
        if gap <= 10:
            assert len(sessions) == 1
            assert logs[2].session_id == first.id
            assert first.ended_at is None
        else:
            assert len(sessions) == 2
            assert first.ended_at == logs[1].timestamp
            assert logs[2].session_id == sessions[1].id
            assert sessions[1].started_at == logs[2].timestamp
            assert sessions[1].ended_at is None


def test_invalid_input_leaves_both_tables_unchanged(database_engine, clock):
    assert client.post("/calculate", json={"expr": "1+2"}).json()["ok"]
    clock(30)
    assert client.post("/calculate", json={"expr": "1/0"}).json()["ok"] is False
    assert client.post("/calculate", json={"expr": None}).status_code == 422

    with Session(database_engine) as db:
        calculation_session = db.exec(select(CalculationSession)).one()
        log = db.exec(select(CalculatorLog)).one()
        assert calculation_session.ended_at is None
        assert log.expr == "1+2"
        assert log.session_id == calculation_session.id


def test_clear_history_cascades_to_logs(database_engine, clock):
    for elapsed in (0, 5, 20):
        clock(elapsed)
        assert client.post("/calculate", json={"expr": "1+2"}).json()["ok"]

    with Session(database_engine) as db:
        assert len(db.exec(select(CalculationSession)).all()) == 2
        assert len(db.exec(select(CalculatorLog)).all()) == 3
    assert client.delete("/history").json() == {"ok": True, "cleared": True}
    assert client.get("/history").json() == []
    with Session(database_engine) as db:
        assert db.exec(select(CalculationSession)).all() == []
        assert db.exec(select(CalculatorLog)).all() == []
