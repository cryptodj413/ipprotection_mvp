"""Database models for IP Protection Platform."""
from sqlalchemy import (
    Column, Integer, String, DateTime, Boolean, Text, 
    ForeignKey, Numeric, JSON, Enum as SQLEnum
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
import enum

Base = declarative_base()


class WalletStatus(str, enum.Enum):
    """Wallet status enumeration."""
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    FUNDING = "FUNDING"
    ERROR = "ERROR"


class WalletType(str, enum.Enum):
    """Wallet type enumeration."""
    ORG_MASTER = "ORG_MASTER"
    PLATFORM_FUNDING = "PLATFORM_FUNDING"


class TransactionType(str, enum.Enum):
    """XRPL transaction type enumeration."""
    DIDSET = "DIDSET"
    PAYMENT_MEMO = "PAYMENT_MEMO"
    FUNDING = "FUNDING"


class TransactionStatus(str, enum.Enum):
    """Transaction status enumeration."""
    PENDING = "PENDING"
    SUBMITTED = "SUBMITTED"
    CONFIRMED = "CONFIRMED"
    FAILED = "FAILED"


class Organization(Base):
    """Organization model."""
    __tablename__ = "organizations"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, unique=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    wallets = relationship("Wallet", back_populates="organization")
    users = relationship("User", back_populates="organization")
    ip_items = relationship("IPItem", back_populates="organization")


class Wallet(Base):
    """Wallet model for XRPL accounts."""
    __tablename__ = "wallets"
    
    id = Column(Integer, primary_key=True, index=True)
    org_id = Column(Integer, ForeignKey("organizations.id"), nullable=True)
    xrpl_address = Column(String(255), nullable=False, unique=True, index=True)
    key_id = Column(String(255), nullable=False, unique=True, index=True)
    type = Column(SQLEnum(WalletType), nullable=False, default=WalletType.ORG_MASTER)
    status = Column(SQLEnum(WalletStatus), nullable=False, default=WalletStatus.FUNDING)
    balance_xrp = Column(Numeric(20, 6), default=0)
    sequence = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    last_synced_at = Column(DateTime(timezone=True))
    
    # Relationships
    organization = relationship("Organization", back_populates="wallets")
    transactions = relationship("BlockchainTransaction", back_populates="wallet")
    did_entries = relationship("DIDEntry", back_populates="wallet")


class DIDEntry(Base):
    """DID ledger entry model."""
    __tablename__ = "did_entries"
    
    id = Column(Integer, primary_key=True, index=True)
    wallet_id = Column(Integer, ForeignKey("wallets.id"), nullable=False)
    did_document = Column(JSON, nullable=True)
    uri = Column(Text, nullable=True)
    data = Column(Text, nullable=True)  # Hex-encoded binary data
    ledger_index = Column(Integer, nullable=True)
    tx_hash = Column(String(64), nullable=True, unique=True, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    wallet = relationship("Wallet", back_populates="did_entries")


class BlockchainTransaction(Base):
    """Blockchain transaction record."""
    __tablename__ = "blockchain_transactions"
    
    id = Column(Integer, primary_key=True, index=True)
    wallet_id = Column(Integer, ForeignKey("wallets.id"), nullable=False)
    tx_type = Column(SQLEnum(TransactionType), nullable=False)
    tx_hash = Column(String(64), nullable=True, unique=True, index=True)
    tx_blob = Column(Text, nullable=True)  # Signed transaction blob
    status = Column(SQLEnum(TransactionStatus), nullable=False, default=TransactionStatus.PENDING)
    ledger_index = Column(Integer, nullable=True)
    error_message = Column(Text, nullable=True)
    tx_metadata = Column(JSON, nullable=True)  # Additional transaction data (renamed from metadata - reserved word)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    confirmed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    wallet = relationship("Wallet", back_populates="transactions")
    ip_items = relationship("IPItem", back_populates="transaction")


class IPItem(Base):
    """IP item (file) model."""
    __tablename__ = "ip_items"
    
    id = Column(Integer, primary_key=True, index=True)
    org_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)
    transaction_id = Column(Integer, ForeignKey("blockchain_transactions.id"), nullable=True)
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(512), nullable=False)  # Encrypted file path
    file_hash = Column(String(64), nullable=False, index=True)  # SHA-256
    file_size = Column(Integer, nullable=False)
    mime_type = Column(String(100), nullable=True)
    uploaded_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # Nullable for demo
    project_folder = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    organization = relationship("Organization", back_populates="ip_items")
    transaction = relationship("BlockchainTransaction", back_populates="ip_items")
    uploader = relationship("User", foreign_keys=[uploaded_by_user_id])


class User(Base):
    """User model."""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), nullable=False, unique=True, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=True)
    role = Column(String(50), nullable=False)  # SUPER_ADMIN, ORG_ADMIN, USER, VIEWER
    org_id = Column(Integer, ForeignKey("organizations.id"), nullable=True)
    is_active = Column(Boolean, default=True)
    two_fa_enabled = Column(Boolean, default=False)
    two_fa_secret = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    last_login_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    organization = relationship("Organization", back_populates="users")


class AuditLog(Base):
    """Audit log for all system activity."""
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    org_id = Column(Integer, ForeignKey("organizations.id"), nullable=True)
    action_type = Column(String(100), nullable=False)  # LOGIN, UPLOAD, VIEW, etc.
    resource_type = Column(String(100), nullable=True)  # FILE, USER, WALLET, etc.
    resource_id = Column(Integer, nullable=True)
    ip_address = Column(String(45), nullable=True)
    details = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)

