from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func

from database import Base


class SymptomLog(Base):
    __tablename__ = "symptom_logs"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(String, nullable=False, index=True)
    description = Column(String, nullable=False)
    severity = Column(Integer, nullable=False)
    timestamp = Column(DateTime, nullable=False, index=True, default=func.now())
