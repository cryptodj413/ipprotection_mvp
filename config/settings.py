"""Application configuration settings."""
from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Database
    database_url: str
    vault_database_url: str
    
    # Key Vault
    vault_master_key_path: str = "/secure/vault/master.key"
    vault_encryption_algorithm: str = "AES-256-GCM"
    
    # XRPL
    xrpl_node_url: str = "wss://s.altnet.rippletest.net:51233"
    xrpl_node_http_url: str = "https://s.altnet.rippletest.net:51234"
    xrpl_network: str = "testnet"
    platform_funding_wallet_seed: Optional[str] = None
    
    # Application
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    
    # File Storage
    file_storage_path: str = "/secure/storage/files"
    max_file_size_mb: int = 500
    encryption_key_path: str = "/secure/storage/encryption.key"
    
    # Redis
    redis_url: str = "redis://localhost:6379/0"
    
    # Logging
    log_level: str = "INFO"
    
    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()

