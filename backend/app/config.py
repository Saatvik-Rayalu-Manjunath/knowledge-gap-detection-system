from pydantic_settings import BaseSettings
class Settings(BaseSettings):
    QDRANT_URL: str = "http://qdrant:6333"
    COLLECTION_NAME: str = "kb_chunks"
    CONV_COLLECTION: str = "conv_stream"
    TRANSCRIPTS_COLLECTION: str = "transcripts_stream"
    DRAFTS_COLLECTION: str = "kb_drafts"
    EMBED_MODEL: str = "/models/embeddings/bge-small-en-v1.5"
    TRANSFORMERS_OFFLINE: int = 1
    HF_HUB_OFFLINE: int = 1
    RUNPOD_ENDPOINT_ID: str = ""
    RUNPOD_API_KEY: str = ""
    RUNPOD_SYNC: int = 0
    RUNPOD_TIMEOUT_S: int = 120
    N_CTX: int = 2048
    TEMPERATURE: float = 0.2
    TOPK: int = 8
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    GAP_THRESHOLD: float = 0.75
    STALE_DAYS: int = 90
    MIN_OCCURRENCES_FOR_DRAFT: int = 1
    WINDOW_HOURS: int = 24
    ENABLE_AUTODRAFT: int = 1
    WORKER_SLEEP_SECS: int = 10
    PYTHONUNBUFFERED: int = 1
    
    # Zendesk Integration Settings
    ZENDESK_BASE_URL: str = ""
    ZENDESK_EMAIL: str = ""
    ZENDESK_API_TOKEN: str = ""
    ZENDESK_RATE_LIMIT_PER_MINUTE: int = 100
    ZENDESK_MAX_RETRIES: int = 3
    ZENDESK_TIMEOUT_SECONDS: int = 30
    
    class Config:
        env_file = ".env"
        extra = "ignore"
settings = Settings()
