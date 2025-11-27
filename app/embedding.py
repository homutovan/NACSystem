from sentence_transformers import SentenceTransformer


# Инициализация клиентов
model = SentenceTransformer(
    "all-MiniLM-L6-v2",
    cache_folder="model_cache",
)


def generate_embedding(text: str) -> list[float]:
    """Генерация векторного представления для текста"""
    return model.encode(text).tolist()
