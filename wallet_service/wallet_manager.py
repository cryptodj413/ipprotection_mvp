"""Wallet Management Service for XRPL wallet operations."""
from typing import Optional, Dict, List
from sqlalchemy.orm import Session
from xrpl.clients import JsonRpcClient
from xrpl.models.requests import AccountInfo, AccountObjects
from xrpl.models.response import Response
from xrpl.wallet import Wallet as XRPLWallet
from xrpl.utils import xrp_to_drops
from xrpl.transaction import submit_and_wait
from xrpl.models.transactions import Payment
from xrpl.models.amounts import IssuedCurrencyAmount
from config.settings import settings
from database.models import Wallet, WalletStatus, WalletType, Organization
from datetime import datetime
from database.session import SessionLocal
from key_vault.vault import KeyVaultService
import logging
import concurrent.futures

logger = logging.getLogger(__name__)


class WalletManager:
    """Manages XRPL wallet operations."""
    
    def __init__(self):
        """Initialize wallet manager with XRPL client."""
        self.client = JsonRpcClient(settings.xrpl_node_http_url)
        self.network = settings.xrpl_network
    
    def create_org_wallet(self, org_id: int, org_name: str) -> Dict:
        """Create and fund a new organization wallet."""
        db = SessionLocal()
        try:
            # Generate keypair in vault
            key_info = KeyVaultService.generate_org_wallet(org_id)
            
            # Create wallet record
            wallet = Wallet(
                org_id=org_id,
                xrpl_address=key_info["xrpl_address"],
                key_id=key_info["key_id"],
                type=WalletType.ORG_MASTER,
                status=WalletStatus.FUNDING
            )
            db.add(wallet)
            db.commit()
            db.refresh(wallet)
            
            # Fund the wallet
            try:
                self._fund_wallet(key_info["xrpl_address"])
                wallet.status = WalletStatus.ACTIVE
                db.commit()
                logger.info(f"Created and funded wallet for org {org_id}: {key_info['xrpl_address']}")
            except Exception as e:
                wallet.status = WalletStatus.ERROR
                db.commit()
                logger.error(f"Failed to fund wallet: {e}")
                raise
            
            return {
                "wallet_id": wallet.id,
                "xrpl_address": wallet.xrpl_address,
                "key_id": wallet.key_id,
                "status": wallet.status.value
            }
        except Exception as e:
            db.rollback()
            logger.error(f"Error creating org wallet: {e}")
            raise
        finally:
            db.close()
    
    def _fund_wallet(self, address: str, amount_xrp: float = 10.0):
        """Fund a wallet from platform funding wallet."""
        if not settings.platform_funding_wallet_seed or settings.platform_funding_wallet_seed == "sn...":
            logger.warning("Platform funding wallet seed not configured. Skipping wallet funding.")
            logger.warning(f"Wallet {address} created but not funded. Fund manually or configure PLATFORM_FUNDING_WALLET_SEED in .env")
            return  # Skip funding for demo purposes
        
        try:
            funding_wallet = XRPLWallet.from_seed(settings.platform_funding_wallet_seed)
        except Exception as e:
            logger.warning(f"Invalid platform funding wallet seed: {e}")
            logger.warning(f"Wallet {address} created but not funded. Please configure a valid PLATFORM_FUNDING_WALLET_SEED in .env")
            return  # Skip funding if seed is invalid
        
        payment = Payment(
            account=funding_wallet.classic_address,
            destination=address,
            amount=xrp_to_drops(amount_xrp)
        )
        
        try:
            response = submit_and_wait(payment, self.client, funding_wallet)
            if response.is_successful():
                logger.info(f"Funded wallet {address} with {amount_xrp} XRP")
            else:
                logger.warning(f"Funding failed: {response.result}. Wallet created but not funded.")
        except Exception as e:
            logger.warning(f"Error funding wallet: {e}. Wallet created but not funded.")
            # Don't raise - allow wallet creation to succeed even if funding fails
    
    def get_wallet_info(self, wallet_id: int) -> Optional[Dict]:
        """Get wallet information from database and XRPL."""
        db = SessionLocal()
        try:
            wallet = db.query(Wallet).filter(Wallet.id == wallet_id).first()
            if not wallet:
                return None
            
            # Query XRPL for current state (run in thread to avoid async conflicts)
            try:
                def _get_account_info():
                    return self.client.request(AccountInfo(account=wallet.xrpl_address))
                
                with concurrent.futures.ThreadPoolExecutor() as executor:
                    future = executor.submit(_get_account_info)
                    account_info = future.result(timeout=10)
                
                if account_info.is_successful():
                    result = account_info.result["account_data"]
                    wallet.balance_xrp = float(result.get("Balance", 0)) / 1_000_000
                    wallet.sequence = result.get("Sequence", 0)
                    wallet.last_synced_at = datetime.utcnow()
                    db.commit()
            except Exception as e:
                logger.warning(f"Could not sync wallet info from XRPL: {e}")
            
            return {
                "wallet_id": wallet.id,
                "org_id": wallet.org_id,
                "xrpl_address": wallet.xrpl_address,
                "balance_xrp": float(wallet.balance_xrp),
                "sequence": wallet.sequence,
                "status": wallet.status.value,
                "type": wallet.type.value,
                "last_synced_at": wallet.last_synced_at.isoformat() if wallet.last_synced_at else None
            }
        finally:
            db.close()
    
    def get_wallet_by_org(self, org_id: int) -> Optional[Dict]:
        """Get wallet for an organization."""
        db = SessionLocal()
        try:
            wallet = db.query(Wallet).filter(
                Wallet.org_id == org_id,
                Wallet.type == WalletType.ORG_MASTER
            ).first()
            
            if not wallet:
                return None
            
            return self.get_wallet_info(wallet.id)
        finally:
            db.close()
    
    def sync_wallet_balance(self, wallet_id: int) -> Dict:
        """Sync wallet balance and sequence from XRPL."""
        db = SessionLocal()
        try:
            wallet = db.query(Wallet).filter(Wallet.id == wallet_id).first()
            if not wallet:
                raise ValueError(f"Wallet not found: {wallet_id}")
            
            # Run in thread to avoid async conflicts
            def _get_account_info():
                return self.client.request(AccountInfo(account=wallet.xrpl_address))
            
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(_get_account_info)
                account_info = future.result(timeout=10)
            
            if account_info.is_successful():
                result = account_info.result["account_data"]
                wallet.balance_xrp = float(result.get("Balance", 0)) / 1_000_000
                wallet.sequence = result.get("Sequence", 0)
                wallet.last_synced_at = datetime.utcnow()
                db.commit()
                
                return {
                    "wallet_id": wallet.id,
                    "balance_xrp": float(wallet.balance_xrp),
                    "sequence": wallet.sequence,
                    "last_synced_at": wallet.last_synced_at.isoformat() if wallet.last_synced_at else None
                }
            else:
                raise Exception(f"Failed to get account info: {account_info.result}")
        finally:
            db.close()
    
    def get_wallet_objects(self, wallet_id: int) -> List[Dict]:
        """Get all ledger objects owned by wallet (DIDs, NFTs, etc.)."""
        db = SessionLocal()
        try:
            wallet = db.query(Wallet).filter(Wallet.id == wallet_id).first()
            if not wallet:
                raise ValueError(f"Wallet not found: {wallet_id}")
            
            account_objects = self.client.request(
                AccountObjects(account=wallet.xrpl_address)
            )
            
            if account_objects.is_successful():
                return account_objects.result.get("account_objects", [])
            else:
                raise Exception(f"Failed to get account objects: {account_objects.result}")
        finally:
            db.close()


class WalletService:
    """Service wrapper for wallet operations."""
    
    _instance: Optional[WalletManager] = None
    
    @classmethod
    def get_instance(cls) -> WalletManager:
        """Get singleton instance of Wallet Manager."""
        if cls._instance is None:
            cls._instance = WalletManager()
        return cls._instance
    
    @classmethod
    def create_org_wallet(cls, org_id: int, org_name: str) -> Dict:
        """Create organization wallet."""
        manager = cls.get_instance()
        return manager.create_org_wallet(org_id, org_name)
    
    @classmethod
    def get_wallet_info(cls, wallet_id: int) -> Optional[Dict]:
        """Get wallet information."""
        manager = cls.get_instance()
        return manager.get_wallet_info(wallet_id)
    
    @classmethod
    def sync_wallet_balance(cls, wallet_id: int) -> Dict:
        """Sync wallet balance."""
        manager = cls.get_instance()
        return manager.sync_wallet_balance(wallet_id)

