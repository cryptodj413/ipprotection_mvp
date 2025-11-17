"""Key Vault Service for secure key generation, encryption, and storage."""
import os
import secrets
from typing import Optional, Tuple
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from xrpl.wallet import Wallet as XRPLWallet
from xrpl.core import addresscodec
from sqlalchemy.orm import Session
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from config.settings import settings
from .models import VaultKey, KeyAlgorithm, Base
import json
import logging

logger = logging.getLogger(__name__)


class KeyVault:
    """Key Vault for secure key management."""
    
    def __init__(self, master_key: Optional[bytes] = None):
        """Initialize key vault with master key."""
        if master_key is None:
            master_key = self._load_master_key()
        self.master_key = master_key
        self._init_database()
    
    def _load_master_key(self) -> bytes:
        """Load master key from file or generate if not exists."""
        key_path = settings.vault_master_key_path
        
        if os.path.exists(key_path):
            with open(key_path, 'rb') as f:
                return f.read()
        else:
            # Generate new master key
            master_key = secrets.token_bytes(32)  # 256 bits for AES-256
            os.makedirs(os.path.dirname(key_path), exist_ok=True)
            with open(key_path, 'wb') as f:
                f.write(master_key)
            logger.warning(f"Generated new master key at {key_path}")
            return master_key
    
    def _init_database(self):
        """Initialize vault database."""
        # Convert postgres:// to postgresql:// for SQLAlchemy compatibility
        vault_url = settings.vault_database_url.replace("postgres://", "postgresql://", 1)
        engine = create_engine(vault_url)
        Base.metadata.create_all(engine)
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    def _derive_key(self, salt: bytes) -> bytes:
        """Derive encryption key from master key using PBKDF2."""
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
            backend=default_backend()
        )
        return kdf.derive(self.master_key)
    
    def _encrypt_seed(self, seed: str) -> Tuple[str, str]:
        """Encrypt seed using AES-256-GCM."""
        salt = secrets.token_bytes(16)
        key = self._derive_key(salt)
        
        aesgcm = AESGCM(key)
        nonce = secrets.token_bytes(12)  # 96 bits for GCM
        encrypted = aesgcm.encrypt(nonce, seed.encode('utf-8'), None)
        
        # Combine salt + nonce + encrypted data
        combined = salt + nonce + encrypted
        return combined.hex(), salt.hex()
    
    def _decrypt_seed(self, encrypted_hex: str, salt_hex: str) -> str:
        """Decrypt seed using AES-256-GCM."""
        combined = bytes.fromhex(encrypted_hex)
        salt = bytes.fromhex(salt_hex)
        
        key = self._derive_key(salt)
        nonce = combined[16:28]  # After 16-byte salt
        encrypted = combined[28:]  # Rest is encrypted data
        
        aesgcm = AESGCM(key)
        decrypted = aesgcm.decrypt(nonce, encrypted, None)
        return decrypted.decode('utf-8')
    
    def generate_keypair(self, key_id: str, algorithm: KeyAlgorithm = KeyAlgorithm.ED25519) -> dict:
        """Generate new XRPL keypair and store encrypted seed."""
        # Generate XRPL wallet (Ed25519 by default)
        wallet = XRPLWallet.create()
        
        # Encrypt the seed
        encrypted_seed, salt = self._encrypt_seed(wallet.seed)
        
        # Store in database
        db = self.SessionLocal()
        try:
            vault_key = VaultKey(
                key_id=key_id,
                encrypted_seed=json.dumps({"data": encrypted_seed, "salt": salt}),
                public_key=wallet.public_key,
                xrpl_address=wallet.classic_address,
                algorithm=algorithm
            )
            db.add(vault_key)
            db.commit()
            db.refresh(vault_key)
            
            logger.info(f"Generated new keypair for key_id: {key_id}, address: {wallet.classic_address}")
            
            return {
                "key_id": key_id,
                "public_key": wallet.public_key,
                "xrpl_address": wallet.classic_address,
                "algorithm": algorithm.value
            }
        except Exception as e:
            db.rollback()
            logger.error(f"Error generating keypair: {e}")
            raise
        finally:
            db.close()
    
    def get_seed(self, key_id: str) -> str:
        """Retrieve and decrypt seed for signing."""
        db = self.SessionLocal()
        try:
            vault_key = db.query(VaultKey).filter(VaultKey.key_id == key_id).first()
            if not vault_key:
                raise ValueError(f"Key not found: {key_id}")
            
            encrypted_data = json.loads(vault_key.encrypted_seed)
            seed = self._decrypt_seed(encrypted_data["data"], encrypted_data["salt"])
            return seed
        finally:
            db.close()
    
    def get_key_info(self, key_id: str) -> Optional[dict]:
        """Get key information without decrypting seed."""
        db = self.SessionLocal()
        try:
            vault_key = db.query(VaultKey).filter(VaultKey.key_id == key_id).first()
            if not vault_key:
                return None
            
            return {
                "key_id": vault_key.key_id,
                "public_key": vault_key.public_key,
                "xrpl_address": vault_key.xrpl_address,
                "algorithm": vault_key.algorithm.value,
                "created_at": vault_key.created_at.isoformat() if vault_key.created_at else None
            }
        finally:
            db.close()
    
    def get_key_by_address(self, xrpl_address: str) -> Optional[dict]:
        """Get key information by XRPL address."""
        db = self.SessionLocal()
        try:
            vault_key = db.query(VaultKey).filter(VaultKey.xrpl_address == xrpl_address).first()
            if not vault_key:
                return None
            
            return {
                "key_id": vault_key.key_id,
                "public_key": vault_key.public_key,
                "xrpl_address": vault_key.xrpl_address,
                "algorithm": vault_key.algorithm.value
            }
        finally:
            db.close()


class KeyVaultService:
    """Service wrapper for Key Vault operations."""
    
    _instance: Optional[KeyVault] = None
    
    @classmethod
    def get_instance(cls) -> KeyVault:
        """Get singleton instance of Key Vault."""
        if cls._instance is None:
            cls._instance = KeyVault()
        return cls._instance
    
    @classmethod
    def generate_org_wallet(cls, org_id: int) -> dict:
        """Generate wallet for an organization."""
        vault = cls.get_instance()
        key_id = f"org_{org_id}_master"
        return vault.generate_keypair(key_id, KeyAlgorithm.ED25519)
    
    @classmethod
    def get_wallet_seed(cls, key_id: str) -> str:
        """Get wallet seed for signing."""
        vault = cls.get_instance()
        return vault.get_seed(key_id)
    
    @classmethod
    def get_wallet_info(cls, key_id: str) -> Optional[dict]:
        """Get wallet information."""
        vault = cls.get_instance()
        return vault.get_key_info(key_id)

