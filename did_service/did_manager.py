"""XRPL DID Integration Service."""
from typing import Optional, Dict
from sqlalchemy.orm import Session
from xrpl.clients import JsonRpcClient
from xrpl.models.requests import AccountObjects
from xrpl.models.response import Response
from config.settings import settings
from database.models import Wallet, DIDEntry, Organization, WalletType
from database.session import SessionLocal
from signer_service.signer import SignerService
import json
import logging

logger = logging.getLogger(__name__)


class DIDManager:
    """Manages XRPL DID operations."""
    
    def __init__(self):
        """Initialize DID manager."""
        self.client = JsonRpcClient(settings.xrpl_node_http_url)
        self.network = settings.xrpl_network
    
    def create_org_did(self, org_id: int, org_name: str, service_endpoint: Optional[str] = None) -> Dict:
        """Create DID for an organization."""
        db = SessionLocal()
        try:
            # Get organization wallet
            wallet = db.query(Wallet).filter(
                Wallet.org_id == org_id,
                Wallet.type == WalletType.ORG_MASTER
            ).first()
            
            if not wallet:
                raise ValueError(f"Wallet not found for org {org_id}")
            
            # Build DID document
            did_id = f"did:xrpl:{self.network}:{wallet.xrpl_address}"
            
            # Get public key from vault
            from key_vault.vault import KeyVaultService
            key_info = KeyVaultService.get_wallet_info(wallet.key_id)
            
            did_document = {
                "@context": ["https://www.w3.org/ns/did/v1"],
                "id": did_id,
                "verificationMethod": [{
                    "id": f"{did_id}#org-key-1",
                    "type": "Ed25519VerificationKey2018",
                    "controller": did_id,
                    "publicKeyMultibase": key_info["public_key"]
                }],
                "service": [{
                    "id": f"{did_id}#ip-cert-service",
                    "type": "IPProofService",
                    "serviceEndpoint": service_endpoint or f"https://ip-platform.example.com/did/{wallet.xrpl_address}"
                }]
            }
            
            # Create DIDSet transaction
            result = SignerService.sign_didset(
                wallet_id=wallet.id,
                did_document=did_document,
                uri=f"https://ip-platform.example.com/did/{wallet.xrpl_address}/v1"
            )
            
            if not result.get("success"):
                raise Exception(f"Failed to create DID: {result.get('error')}")
            
            # Store DID entry
            did_entry = DIDEntry(
                wallet_id=wallet.id,
                did_document=did_document,
                uri=f"https://ip-platform.example.com/did/{wallet.xrpl_address}/v1",
                ledger_index=result.get("ledger_index"),
                tx_hash=result.get("tx_hash")
            )
            db.add(did_entry)
            db.commit()
            db.refresh(did_entry)
            
            logger.info(f"Created DID for org {org_id}: {did_id}")
            
            return {
                "did_id": did_id,
                "did_entry_id": did_entry.id,
                "tx_hash": result.get("tx_hash"),
                "ledger_index": result.get("ledger_index"),
                "did_document": did_document
            }
        except Exception as e:
            db.rollback()
            logger.error(f"Error creating org DID: {e}")
            raise
        finally:
            db.close()
    
    def get_org_did(self, org_id: int) -> Optional[Dict]:
        """Get DID for an organization."""
        db = SessionLocal()
        try:
            wallet = db.query(Wallet).filter(
                Wallet.org_id == org_id,
                Wallet.type == WalletType.ORG_MASTER
            ).first()
            
            if not wallet:
                return None
            
            did_entry = db.query(DIDEntry).filter(
                DIDEntry.wallet_id == wallet.id
            ).order_by(DIDEntry.created_at.desc()).first()
            
            if not did_entry:
                return None
            
            return {
                "did_id": f"did:xrpl:{self.network}:{wallet.xrpl_address}",
                "did_entry_id": did_entry.id,
                "did_document": did_entry.did_document,
                "uri": did_entry.uri,
                "tx_hash": did_entry.tx_hash,
                "ledger_index": did_entry.ledger_index,
                "created_at": did_entry.created_at.isoformat() if did_entry.created_at else None
            }
        finally:
            db.close()
    
    def update_did_data(self, org_id: int, data: Dict) -> Dict:
        """Update DID data field with batch information."""
        db = SessionLocal()
        try:
            wallet = db.query(Wallet).filter(
                Wallet.org_id == org_id,
                Wallet.type == WalletType.ORG_MASTER
            ).first()
            
            if not wallet:
                raise ValueError(f"Wallet not found for org {org_id}")
            
            # Get existing DID entry
            did_entry = db.query(DIDEntry).filter(
                DIDEntry.wallet_id == wallet.id
            ).order_by(DIDEntry.created_at.desc()).first()
            
            if not did_entry:
                raise ValueError(f"DID not found for org {org_id}")
            
            # Update DID with new data
            data_hex = json.dumps(data).encode('utf-8').hex()
            
            result = SignerService.sign_didset(
                wallet_id=wallet.id,
                did_document=did_entry.did_document,
                uri=did_entry.uri,
                data=data_hex
            )
            
            if not result.get("success"):
                raise Exception(f"Failed to update DID: {result.get('error')}")
            
            # Update DID entry
            did_entry.data = data_hex
            did_entry.ledger_index = result.get("ledger_index")
            did_entry.tx_hash = result.get("tx_hash")
            db.commit()
            
            return {
                "success": True,
                "tx_hash": result.get("tx_hash"),
                "ledger_index": result.get("ledger_index")
            }
        except Exception as e:
            db.rollback()
            logger.error(f"Error updating DID data: {e}")
            raise
        finally:
            db.close()
    
    def anchor_file_proof(self, wallet_id: int, file_hash: str, file_id: str, 
                         mime_type: Optional[str] = None) -> Dict:
        """Anchor file proof to blockchain using Payment with Memo."""
        return SignerService.sign_payment_memo(
            wallet_id=wallet_id,
            file_hash=file_hash,
            file_id=file_id,
            mime_type=mime_type
        )


class DIDService:
    """Service wrapper for DID operations."""
    
    _instance: Optional[DIDManager] = None
    
    @classmethod
    def get_instance(cls) -> DIDManager:
        """Get singleton instance of DID Manager."""
        if cls._instance is None:
            cls._instance = DIDManager()
        return cls._instance
    
    @classmethod
    def create_org_did(cls, org_id: int, org_name: str, service_endpoint: Optional[str] = None) -> Dict:
        """Create organization DID."""
        manager = cls.get_instance()
        return manager.create_org_did(org_id, org_name, service_endpoint)
    
    @classmethod
    def get_org_did(cls, org_id: int) -> Optional[Dict]:
        """Get organization DID."""
        manager = cls.get_instance()
        return manager.get_org_did(org_id)
    
    @classmethod
    def anchor_file_proof(cls, wallet_id: int, file_hash: str, file_id: str, 
                         mime_type: Optional[str] = None) -> Dict:
        """Anchor file proof to blockchain."""
        manager = cls.get_instance()
        return manager.anchor_file_proof(wallet_id, file_hash, file_id, mime_type)

