import os
import sys
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from database import Base, get_db
from main import app

# Separate temporary SQLite DB for tests
TEST_DB_PATH = "/tmp/opencode/healthtrack_test.db"
if os.path.exists(TEST_DB_PATH):
    os.remove(TEST_DB_PATH)

test_engine = create_engine(
    f"sqlite:///{TEST_DB_PATH}", connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
Base.metadata.create_all(bind=test_engine)


@pytest.fixture
def client():
    return TestClient(app)


def teardown_module(module):
    test_engine.dispose()
    if os.path.exists(TEST_DB_PATH):
        os.remove(TEST_DB_PATH)


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_and_list_symptoms_sorted(client):
    patient_id = "P-SORT"
    base = datetime(2026, 12, 1, 10, 0, 0, tzinfo=timezone.utc)

    # Create logs in descending timestamp order
    for i in range(5, 0, -1):
        timestamp = base + timedelta(minutes=i)
        response = client.post(
            "/symptoms",
            json={
                "patient_id": patient_id,
                "description": f"Symptom {i}",
                "severity": i,
                "timestamp": timestamp.isoformat(),
            },
        )
        assert response.status_code == 201

    response = client.get(f"/patients/{patient_id}/symptoms")
    assert response.status_code == 200
    logs = response.json()
    assert len(logs) == 5

    timestamps = [log["timestamp"] for log in logs]
    assert timestamps == sorted(timestamps)


def test_validation_errors(client):
    # whitespace-only description
    response = client.post(
        "/symptoms",
        json={"patient_id": "P1", "description": "   ", "severity": 5},
    )
    assert response.status_code == 422

    # whitespace-only patient_id
    response = client.post(
        "/symptoms",
        json={"patient_id": "   ", "description": "headache", "severity": 5},
    )
    assert response.status_code == 422

    # severity below range
    response = client.post(
        "/symptoms",
        json={"patient_id": "P1", "description": "headache", "severity": 0},
    )
    assert response.status_code == 422

    # severity above range
    response = client.post(
        "/symptoms",
        json={"patient_id": "P1", "description": "headache", "severity": 11},
    )
    assert response.status_code == 422


def test_trends(client):
    patient_id = "P-TRENDS"
    now = datetime.now(timezone.utc)

    day_5 = (now - timedelta(days=5)).replace(
        hour=10, minute=0, second=0, microsecond=0
    )
    day_5_later = (now - timedelta(days=5)).replace(
        hour=14, minute=0, second=0, microsecond=0
    )
    day_10 = (now - timedelta(days=10)).replace(
        hour=8, minute=0, second=0, microsecond=0
    )
    day_35 = (now - timedelta(days=35)).replace(
        hour=2, minute=0, second=0, microsecond=0
    )

    client.post("/symptoms", json={
        "patient_id": patient_id, "description": "a", "severity": 5,
        "timestamp": day_5.isoformat(),
    })
    client.post("/symptoms", json={
        "patient_id": patient_id, "description": "b", "severity": 7,
        "timestamp": day_5_later.isoformat(),
    })
    client.post("/symptoms", json={
        "patient_id": patient_id, "description": "c", "severity": 3,
        "timestamp": day_10.isoformat(),
    })
    # Older than 30 days - should be excluded
    client.post("/symptoms", json={
        "patient_id": patient_id, "description": "d", "severity": 9,
        "timestamp": day_35.isoformat(),
    })

    response = client.get(f"/patients/{patient_id}/trends")
    assert response.status_code == 200
    trends = response.json()

    dates = [t["date"] for t in trends]
    assert day_5.strftime("%Y-%m-%d") in dates
    assert day_10.strftime("%Y-%m-%d") in dates
    assert day_35.strftime("%Y-%m-%d") not in dates

    for t in trends:
        if t["date"] == day_5.strftime("%Y-%m-%d"):
            assert t["count"] == 2
            assert t["avg_severity"] == 6.0
        if t["date"] == day_10.strftime("%Y-%m-%d"):
            assert t["count"] == 1
            assert t["avg_severity"] == 3.0


def test_unknown_patient_returns_empty_list(client):
    response = client.get("/patients/UNKNOWN/symptoms")
    assert response.status_code == 200
    assert response.json() == []
