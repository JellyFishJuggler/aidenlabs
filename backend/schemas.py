from datetime import datetime, timezone
from pydantic import BaseModel, ConfigDict, Field, field_validator


def _current_utc_time() -> datetime:
    return datetime.now(timezone.utc)


class SymptomLogCreate(BaseModel):
    patient_id: str
    description: str
    severity: int = Field(ge=1, le=10)
    timestamp: datetime = Field(default_factory=_current_utc_time)

    @field_validator("patient_id", "description")
    @classmethod
    def _strip_and_require_non_empty(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("field must not be empty")
        return stripped


class SymptomLogResponse(BaseModel):
    id: int
    patient_id: str
    description: str
    severity: int
    timestamp: datetime

    model_config = ConfigDict(from_attributes=True)
