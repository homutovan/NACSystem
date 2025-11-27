from datetime import datetime

from qdrant_client.models import Filter, FieldCondition, MatchValue

# Вспомогательные функции


def calculate_time_filter(
    timestamp: datetime,
    time_window_minutes: int,
) -> Filter:
    """Создание фильтра по времени"""
    start_time = timestamp.timestamp() - (time_window_minutes * 60)
    end_time = timestamp.timestamp() + (time_window_minutes * 60)

    return Filter(
        must=[
            FieldCondition(key="timestamp", range={"gte": start_time, "lte": end_time})
        ]
    )


def calculate_params_filter(
    device_id: str | None = None,
    severity: str | None = None,
) -> Filter:
    """Создание фильтра по параметрам"""
    filters = []
    if device_id:
        filters.append(
            FieldCondition(key="device_id", match=MatchValue(value=device_id))
        )
    if severity:
        filters.append(FieldCondition(key="severity", match=MatchValue(value=severity)))

        return Filter(must=filters) if filters else None
