# config/settings.py
from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    """Application settings"""
    
    # API Keys
    groq_api_key: str
    brave_api_key: Optional[str] = None
    news_api_key: Optional[str] = None
    serp_api_key: Optional[str] = None
    
    # LLM Configuration
    llm_model: str = "llama-3.1-70b-versatile"
    llm_temperature: float = 0.7
    llm_max_tokens: int = 2000
    
    # API Configuration
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    
    # CORS
    cors_origins: list = ["http://localhost:5173", "http://localhost:3000"]
    
    # Redis (optional)
    redis_url: Optional[str] = "redis://localhost:6379"
    
    # File paths
    export_directory: str = "./exports"
    
    class Config:
        env_file = ".env"
        case_sensitive = False

# Singleton instance
settings = Settings()