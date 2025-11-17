"""Key Vault database models."""
from sqlalchemy import Column, Integer, String, DateTime, Text, Enum as SQLEnum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
import enum

Base = declarative_base()


class KeyAlgorithm(str, enum.Enum):
    """Key algorithm enumeration."""
    ED25519 = "ED25519"
    SECP256K1 = "SECP256K1"


class VaultKey(Base):
    """Vault key storage model."""
    __tablename__ = "vault_keys"
    
    id = Column(Integer, primary_key=True, index=True)
    key_id = Column(String(255), nullable=False, unique=True, index=True)
    encrypted_seed = Column(Text, nullable=False)  # AES-256-GCM encrypted seed
    public_key = Column(String(255), nullable=False)
    xrpl_address = Column(String(255), nullable=False, unique=True, index=True)
    algorithm = Column(SQLEnum(KeyAlgorithm), nullable=False, default=KeyAlgorithm.ED25519)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    rotation_history = Column(Text, nullable=True)  # JSON array of previous key IDs

