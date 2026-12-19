# HealthTrack — Patient Symptom Tracker

HealthTrack is a FastAPI + SQLite backend and a vanilla HTML/CSS/JS frontend that lets you log patient symptoms, view them sorted ascending by timestamp, and see a 30-day average severity line chart. It includes client/server error handling so validation and network issues are surfaced clearly.

## Project Structure

```
aidenlabs/
├── backend/
│   ├── database.py      # SQLite engine, SessionLocal, Base, get_db()
│   ├── models.py        # SymptomLog SQLAlchemy model
│   ├── schemas.py       # Pydantic v2 SymptomLogCreate / SymptomLogResponse
│   ├── main.py          # FastAPI app + endpoints
│   ├── requirements.txt # fastapi, uvicorn[standard], sqlalchemy, pydantic, pytest, httpx
│   ├── tests/
│   │   └── test_api.py  # pytest suite
│   └── .venv/           # local virtual environment (ignored)
├── frontend/
│   ├── index.html       # UI shell + form + table + chart canvas
│   ├── style.css        # clean responsive styling
│   └── app.js           # fetch calls, rendering, error handling
├── .gitignore
└── README.md
```

## Setup & Run

**Backend**
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

The API will be available at `http://127.0.0.1:8000` (docs at `/docs`).

**Frontend**
Open `frontend/index.html` in your browser, or serve it locally:
```bash
cd frontend
python3 -m http.server 5500
```
Then visit `http://localhost:5500`.

**Tests**
```bash
cd backend
pytest
```
Tests run against a temporary SQLite DB at `/tmp/opencode/healthtrack_test.db`, so your real `healthtrack.db` is never touched.

## API Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/health` | GET | Returns `{"status": "ok"}` |
| `/symptoms` | POST | Log a new symptom (body: `patient_id`, `description`, `severity`, optional `timestamp`). Returns 201 on success. |
| `/patients/{patient_id}/symptoms` | GET | Returns all logs for a patient, sorted ascending by `timestamp` (then `id` as tie-breaker). |
| `/patients/{patient_id}/trends` | GET | Returns 30-day average severity grouped by `YYYY-MM-DD` (`date`, `avg_severity`, `count`), sorted ascending by date. |

## Key Design Decisions

- **FastAPI + SQLite + Pydantic v2** for quick local setup and automatic input validation (non-empty stripped text, severity 1–10).
- **Isolated temporary SQLite DB in `pytest`** by overriding `get_db`, so tests never pollute `healthtrack.db`.
- **Ascending timestamp sort** (with `id` as tie-breaker) so latest entries appear at the bottom of the UI table.
- **Last-30-days UTC filtering** on `/trends` so older entries stay in the history table without skewing recent severity averages.
- **Vanilla HTML/CSS/JS + Chart.js CDN** to avoid unnecessary build-tool overhead for a small focused app.

## AI Usage

I used **OpenCode** and **Gemini** mainly to speed up boilerplate setup (FastAPI/SQLAlchemy wiring, Pydantic schemas, basic HTML/CSS/Chart.js scaffolding) and draft the initial `pytest` cases, plus Gemini for breaking down requirements and edge cases.

After generating the code, I reviewed it, ran `pytest` against a separate temp SQLite DB, tested the endpoints through `/docs`, and manually checked the UI edge cases — stopping the backend to confirm network-error feedback works, and adding an older entry (Oct 29) to verify it stays in the table history without showing up in the 30-day trend chart.
