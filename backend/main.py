from datetime import datetime, timedelta, timezone
from collections import defaultdict

from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from database import engine, Base, get_db
from models import SymptomLog
from schemas import SymptomLogCreate, SymptomLogResponse

app = FastAPI(title="HealthTrack API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/symptoms", status_code=201)
def create_symptom(symptom: SymptomLogCreate, db: Session = Depends(get_db)):
    db_log = SymptomLog(
        patient_id=symptom.patient_id,
        description=symptom.description,
        severity=symptom.severity,
        timestamp=symptom.timestamp,
    )
    db.add(db_log)
    db.commit()
    db.refresh(db_log)
    return {
        "message": "Symptom logged successfully",
        "data": SymptomLogResponse.model_validate(db_log),
    }


@app.get("/patients/{patient_id}/symptoms", response_model=list[SymptomLogResponse])
def get_symptoms(patient_id: str, db: Session = Depends(get_db)):
    logs = (
        db.query(SymptomLog)
        .filter(SymptomLog.patient_id == patient_id)
        .order_by(SymptomLog.timestamp.asc(), SymptomLog.id.asc())
        .all()
    )
    return logs


@app.get("/patients/{patient_id}/trends")
def get_trends(patient_id: str, db: Session = Depends(get_db)):
    cutoff = datetime.now(timezone.utc) - timedelta(days=30)
    logs = (
        db.query(SymptomLog)
        .filter(SymptomLog.patient_id == patient_id)
        .filter(SymptomLog.timestamp >= cutoff)
        .all()
    )

    groups: dict[str, list[int]] = defaultdict(list)
    for log in logs:
        date_str = log.timestamp.strftime("%Y-%m-%d")
        groups[date_str].append(log.severity)

    trends = []
    for date_str in sorted(groups.keys()):
        severities = groups[date_str]
        trends.append(
            {
                "date": date_str,
                "avg_severity": round(sum(severities) / len(severities), 2),
                "count": len(severities),
            }
        )
    return trends
