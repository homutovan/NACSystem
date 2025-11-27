from pydantic import BaseModel


class Config(BaseModel):
    API_HOST: str = "localhost"
    API_PORT: str = 8000
    DB_HOST: str = "localhost"
    DB_PORT: int = 6333
    COLLECTION_NAME: str = "network_alerts"


config = Config()
