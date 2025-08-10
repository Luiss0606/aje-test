"""
Configuration module for the AJE Chatbot Backend
"""
from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import Field
import os
from pathlib import Path


class Settings(BaseSettings):
    """Application settings with environment variable support"""
    
    # Application
    app_name: str = Field(default="AJE Chatbot API")
    app_version: str = Field(default="0.1.0")
    debug: bool = Field(default=False)
    environment: str = Field(default="development")
    
    # OpenAI
    openai_api_key: str = Field(default="")
    llm_model: str = Field(default="gpt-4o")
    llm_vision_model: str = Field(default="gpt-4o")
    embedding_model: str = Field(default="text-embedding-3-large")
    llm_temperature: float = Field(default=1)
    
    # ChromaDB
    chroma_persist_directory: str = Field(default="./chroma_db")
    chroma_collection_name: str = Field(default="aje_knowledge_base")
    
    # Vector Store
    vector_store_type: str = Field(default="chroma")
    chunk_size: int = Field(default=400)
    chunk_overlap: int = Field(default=50)
    
    # CORS
    cors_origins: List[str] = Field(default=["http://localhost:3000", "http://localhost:5173"])
    
    # File Upload
    max_file_size: int = Field(default=52428800)  # 50MB
    allowed_extensions: List[str] = Field(default=[".pdf", ".jpg", ".jpeg", ".png", ".gif", ".bmp"])
    
    # Redis
    redis_host: str = Field(default="redis")
    redis_port: int = Field(default=6379)
    redis_db: int = Field(default=0)
    
    # JWT
    secret_key: str = Field(default="change-this-secret-key-in-production")
    algorithm: str = Field(default="HS256")
    access_token_expire_minutes: int = Field(default=30)
    
    # Image Processing
    image_analysis_batch_size: int = Field(default=5)
    image_max_dimension: int = Field(default=2048)
    
    # Paths
    upload_dir: Path = Field(default=Path("./uploads"))
    data_dir: Path = Field(default=Path("./data"))
    
    class Config:
        # Read from process env only; compose passes root .env
        env_file = None
        case_sensitive = False
        
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Ensure directories exist
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        Path(self.chroma_persist_directory).mkdir(parents=True, exist_ok=True)
        

settings = Settings()
