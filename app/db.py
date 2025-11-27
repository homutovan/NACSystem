import logging

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams

from config import config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

qdrant_client = QdrantClient(
    host=config.DB_HOST,
    port=config.DB_PORT,
)


# Инициализация коллекции Qdrant
def init_qdrant_collection():
    try:
        collections = qdrant_client.get_collections().collections
        collection_names = [col.name for col in collections]

        if config.COLLECTION_NAME not in collection_names:
            qdrant_client.create_collection(
                collection_name=config.COLLECTION_NAME,
                vectors_config=VectorParams(size=384, distance=Distance.COSINE),
            )
            logger.info(f"Collection {config.COLLECTION_NAME} created successfully")
        else:
            logger.info(f"Collection {config.COLLECTION_NAME} already exists")
    except Exception as e:
        logger.error(f"Error initializing collection: {e}")
        raise
