import os
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    PROJECT_NAME: str = "HVNH Multi-Agent System"
    API_V1_STR: str = "/api/v1"
    
    # Database
    DATABASE_URL: str
    
    # Security
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # ChromaDB
    CHROMA_DB_HOST: str
    CHROMA_DB_PORT: int
    CHROMA_DB_COLLECTION: str = "hvnh_knowledge_base"
    
    # MinIO
    MINIO_ENDPOINT: str
    MINIO_ACCESS_KEY: str
    MINIO_SECRET_KEY: str
    MINIO_BUCKET_NAME: str = "hvnh-documents"
    MINIO_SECURE: bool = False

    # OpenAI / LLM
    OPENAI_API_KEY: str | None = None
    
    # Tavily (Web Search)
    TAVILY_API_KEY: str | None = None
    
    # n8n Webhook URLs
    N8N_SCRAPE_WEBHOOK_URL: str | None = None
    N8N_SEND_EMAIL_WEBHOOK_URL: str | None = None
    
    # LangSmith
    LANGCHAIN_TRACING_V2: bool = False
    LANGCHAIN_PROJECT: str = "hvnh-multiagent"
    LANGSMITH_API_KEY: str | None = None

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True, extra="ignore")

settings = Settings()
