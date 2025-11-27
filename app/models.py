from datetime import datetime
from typing import Any

from pydantic import BaseModel


# Модели данных
class NetworkAlert(BaseModel):
    device_id: str
    device_type: str
    severity: str
    message: str
    timestamp: datetime
    interface: str | None = None
    ip_address: str | None = None
    additional_info: dict[str, Any] | None = None


class AlertWithCorrelation(NetworkAlert):
    id: str
    correlated_alerts: list[str]
    correlation_score: float


class CorrelationRequest(BaseModel):
    alert_id: str
    time_window_minutes: int = 60
    similarity_threshold: float = 0.7


class CorrelationResult(BaseModel):
    alert_id: str
    correlated_alerts: list[AlertWithCorrelation]
    average_similarity: float
