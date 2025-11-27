import datetime
import logging
import uuid

from fastapi import APIRouter, HTTPException
from qdrant_client.models import PointStruct

from config import config
from db import qdrant_client
from embedding import generate_embedding
from models import (
    NetworkAlert,
    AlertWithCorrelation,
    CorrelationRequest,
    CorrelationResult,
)
from utils import calculate_time_filter, calculate_params_filter

logger = logging.getLogger(__name__)

router = APIRouter()


# API endpoints
@router.post("/alerts/", response_model=dict[str, str])
async def create_alert(alert: NetworkAlert):
    """Создание нового аварийного сообщения"""
    try:
        alert_id = str(uuid.uuid4())

        # Генерация эмбеддинга для сообщения
        embedding_text = f"{alert.device_type} {alert.severity} {alert.message}"
        vector = generate_embedding(embedding_text)

        # Подготовка данных для Qdrant
        point = PointStruct(
            id=alert_id,
            vector=vector,
            payload={
                "id": alert_id,
                "device_id": alert.device_id,
                "device_type": alert.device_type,
                "severity": alert.severity,
                "message": alert.message,
                "timestamp": alert.timestamp.timestamp(),
                "interface": alert.interface,
                "ip_address": alert.ip_address,
                "additional_info": alert.additional_info or {},
            },
        )

        # Сохранение в Qdrant
        qdrant_client.upsert(
            collection_name=config.COLLECTION_NAME,
            wait=True,
            points=[point],
        )

        logger.info(f"Alert created with ID: {alert_id}")
        return {"id": alert_id, "status": "created"}

    except Exception as e:
        logger.error(f"Error creating alert: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/alerts/{alert_id}", response_model=AlertWithCorrelation)
async def get_alert(alert_id: str):
    """Получение информации о конкретном алерте"""
    try:
        points = qdrant_client.retrieve(
            collection_name=config.COLLECTION_NAME,
            ids=[alert_id],
        )

        if not points:
            raise HTTPException(status_code=404, detail="Alert not found")

        point = points[0]
        payload = point.payload

        return AlertWithCorrelation(
            id=payload["id"],
            device_id=payload["device_id"],
            device_type=payload["device_type"],
            severity=payload["severity"],
            message=payload["message"],
            timestamp=datetime.fromtimestamp(payload["timestamp"]),
            interface=payload.get("interface"),
            ip_address=payload.get("ip_address"),
            additional_info=payload.get("additional_info", {}),
            correlated_alerts=[],
            correlation_score=0.0,
        )

    except Exception as e:
        logger.error(f"Error retrieving alert: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/correlation/find", response_model=CorrelationResult)
async def find_correlations(request: CorrelationRequest):
    """Поиск коррелирующих алертов"""
    try:
        # Получаем целевой алерт
        target_points = qdrant_client.retrieve(
            collection_name=config.COLLECTION_NAME,
            ids=[request.alert_id],
        )

        if not target_points:
            raise HTTPException(status_code=404, detail="Alert not found")

        target_point = target_points[0]
        target_payload = target_point.payload
        target_vector = target_point.vector
        target_timestamp = datetime.fromtimestamp(target_payload["timestamp"])

        # Фильтр по времени
        time_filter = calculate_time_filter(
            target_timestamp, request.time_window_minutes
        )

        # Поиск похожих алертов
        search_result = qdrant_client.search(
            collection_name=config.COLLECTION_NAME,
            query_vector=target_vector,
            query_filter=time_filter,
            limit=20,
            score_threshold=request.similarity_threshold,
        )

        # Фильтруем сам алерт и формируем результат
        correlated_alerts = []
        total_similarity = 0
        count = 0

        for point in search_result:
            if point.id != request.alert_id:
                payload = point.payload
                correlated_alert = AlertWithCorrelation(
                    id=payload["id"],
                    device_id=payload["device_id"],
                    device_type=payload["device_type"],
                    severity=payload["severity"],
                    message=payload["message"],
                    timestamp=datetime.fromtimestamp(payload["timestamp"]),
                    interface=payload.get("interface"),
                    ip_address=payload.get("ip_address"),
                    additional_info=payload.get("additional_info", {}),
                    correlated_alerts=[],
                    correlation_score=point.score,
                )
                correlated_alerts.append(correlated_alert)
                total_similarity += point.score
                count += 1

        average_similarity = total_similarity / count if count > 0 else 0

        return CorrelationResult(
            alert_id=request.alert_id,
            correlated_alerts=correlated_alerts,
            average_similarity=average_similarity,
        )

    except Exception as e:
        logger.error(f"Error finding correlations: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/alerts/", response_model=list[AlertWithCorrelation])
async def list_alerts(
    skip: int = 0,
    limit: int = 100,
    device_id: str | None = None,
    severity: str | None = None,
):
    """Получение списка алертов с фильтрацией"""
    try:
        # Создаем фильтр
        query_filter = calculate_params_filter(device_id, severity)
        # Получаем алерты
        points, _ = qdrant_client.scroll(
            collection_name=config.COLLECTION_NAME,
            scroll_filter=query_filter,
            limit=limit,
            offset=skip,
        )

        alerts = []
        for point in points:
            payload = point.payload
            alert = AlertWithCorrelation(
                id=payload["id"],
                device_id=payload["device_id"],
                device_type=payload["device_type"],
                severity=payload["severity"],
                message=payload["message"],
                timestamp=datetime.fromtimestamp(payload["timestamp"]),
                interface=payload.get("interface"),
                ip_address=payload.get("ip_address"),
                additional_info=payload.get("additional_info", {}),
                correlated_alerts=[],
                correlation_score=0.0,
            )
            alerts.append(alert)

        return alerts

    except Exception as e:
        logger.error(f"Error listing alerts: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def health_check():
    """Проверка здоровья системы"""
    try:
        # Проверяем подключение к Qdrant
        qdrant_client.get_collections()

        return {"status": "healthy", "qdrant": "connected", "model": "loaded"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
