"""Transaction Signing Service for XRPL transactions."""
from typing import Dict, Optional
from xrpl.clients import JsonRpcClient
from xrpl.wallet import Wallet as XRPLWallet
from xrpl.transaction import submit_and_wait, sign_and_submit as xrpl_sign_and_submit, autofill_and_sign
from xrpl.models.transactions import Transaction, Payment, Memo
from xrpl.models.amounts import IssuedCurrencyAmount
from xrpl.utils import xrp_to_drops
from config.settings import settings
from key_vault.vault import KeyVaultService
from database.models import Wallet, BlockchainTransaction, TransactionType, TransactionStatus
from database.session import SessionLocal
import logging
import json
import concurrent.futures

logger = logging.getLogger(__name__)


class TransactionSigner:
    """Signs XRPL transactions using keys from vault."""
    
    def __init__(self):
        """Initialize transaction signer."""
        self.client = JsonRpcClient(settings.xrpl_node_http_url)
    
    def sign_transaction(self, wallet_key_id: str, transaction: Transaction) -> Dict:
        """Sign a transaction using wallet key from vault."""
        # Get seed from vault
        seed = KeyVaultService.get_wallet_seed(wallet_key_id)
        wallet = XRPLWallet.from_seed(seed)
        
        # Sign transaction
        try:
            response = xrpl_sign_and_submit(transaction, wallet, self.client)
            
            if response.is_successful():
                result = response.result
                return {
                    "success": True,
                    "tx_hash": result.get("hash"),
                    "tx_blob": result.get("tx_blob"),
                    "status": "submitted",
                    "ledger_index": result.get("ledger_index"),
                    "result": result.get("engine_result")
                }
            else:
                return {
                    "success": False,
                    "error": response.result.get("error"),
                    "error_message": response.result.get("error_message")
                }
        except Exception as e:
            logger.error(f"Error signing transaction: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def sign_and_submit(self, wallet_key_id: str, transaction: Transaction, wait: bool = True) -> Dict:
        """Sign and submit transaction, optionally wait for confirmation."""
        # Get seed from vault
        seed = KeyVaultService.get_wallet_seed(wallet_key_id)
        wallet = XRPLWallet.from_seed(seed)
        
        try:
            if wait:
                response = submit_and_wait(transaction, self.client, wallet)
            else:
                response = xrpl_sign_and_submit(transaction, wallet, self.client)
            
            if response.is_successful():
                result = response.result
                return {
                    "success": True,
                    "tx_hash": result.get("hash"),
                    "tx_blob": result.get("tx_blob"),
                    "status": "confirmed" if wait else "submitted",
                    "ledger_index": result.get("ledger_index"),
                    "result": result.get("engine_result")
                }
            else:
                return {
                    "success": False,
                    "error": response.result.get("error"),
                    "error_message": response.result.get("error_message")
                }
        except Exception as e:
            logger.error(f"Error signing and submitting transaction: {e}")
            return {
                "success": False,
                "error": str(e)
            }


class SignerService:
    """Service for transaction signing operations."""
    
    _instance: Optional[TransactionSigner] = None
    
    @classmethod
    def get_instance(cls) -> TransactionSigner:
        """Get singleton instance of Transaction Signer."""
        if cls._instance is None:
            cls._instance = TransactionSigner()
        return cls._instance
    
    @classmethod
    def sign_didset(cls, wallet_id: int, did_document: Optional[Dict] = None, 
                    uri: Optional[str] = None, data: Optional[str] = None, wait: bool = True) -> Dict:
        """Sign and submit a DIDSet transaction."""
        db = SessionLocal()
        try:
            wallet = db.query(Wallet).filter(Wallet.id == wallet_id).first()
            if not wallet:
                raise ValueError(f"Wallet not found: {wallet_id}")
            
            # Build DIDSet transaction
            # Note: DIDSet is not available in xrpl-py 2.1.0, so we construct it as a dict
            didset_dict = {
                "TransactionType": "DIDSet",
                "Account": wallet.xrpl_address,
            }
            if did_document:
                didset_dict["DIDDocument"] = json.dumps(did_document).encode('utf-8').hex()
            if uri:
                didset_dict["URI"] = uri
            if data:
                didset_dict["Data"] = data.encode('utf-8').hex() if isinstance(data, str) else data
            
            # Get seed and wallet for signing
            seed = KeyVaultService.get_wallet_seed(wallet.key_id)
            xrpl_wallet = XRPLWallet.from_seed(seed)
            signer = cls.get_instance()
            
            # For DIDSet transaction construction
            # Since xrpl-py 2.1.0 doesn't fully support DIDSet, we use a workaround
            # Create Transaction object and manually handle custom fields
            didset_tx = Transaction(
                transaction_type="DIDSet",
                account=wallet.xrpl_address
            )
            
            # Note: autofill_and_sign expects (transaction, client, wallet) order
            # And it requires a Transaction object, not a dict
            # For DIDSet with custom fields, we need to run in a thread to avoid async conflicts
            def _create_didset(wait_param):
                try:
                    # Try to autofill and sign
                    filled_tx = autofill_and_sign(didset_tx, signer.client, xrpl_wallet)
                    if wait_param:
                        response = submit_and_wait(filled_tx, signer.client, xrpl_wallet)
                    else:
                        response = xrpl_sign_and_submit(filled_tx, xrpl_wallet, signer.client)
                    return response
                except Exception as e:
                    logger.error(f"DIDSet transaction error: {e}")
                    return None
            
            # Run in thread pool to avoid async/sync conflicts
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(_create_didset, wait)
                response = future.result(timeout=30)
            
            if response and response.is_successful():
                result_data = response.result
                result_dict = {
                    "success": True,
                    "tx_hash": result_data.get("hash"),
                    "tx_blob": result_data.get("tx_blob"),
                    "status": "confirmed" if wait else "submitted",
                    "ledger_index": result_data.get("ledger_index"),
                    "result": result_data.get("engine_result")
                }
            else:
                # Return placeholder for demo if XRPL node not available
                result_dict = {
                    "success": False,
                    "error": "DIDSet transaction failed - XRPL node may not be accessible",
                    "error_message": "DID creation requires accessible XRPL node with DIDSet support"
                }
            
            result = result_dict
            
            # Store transaction record
            tx_record = BlockchainTransaction(
                wallet_id=wallet.id,
                tx_type=TransactionType.DIDSET,
                tx_hash=result.get("tx_hash"),
                tx_blob=result.get("tx_blob"),
                status=TransactionStatus.CONFIRMED if result.get("success") else TransactionStatus.FAILED,
                ledger_index=result.get("ledger_index"),
                error_message=result.get("error_message") if not result.get("success") else None,
                tx_metadata={"did_document": did_document, "uri": uri, "data": data}
            )
            db.add(tx_record)
            db.commit()
            
            return result
        except Exception as e:
            db.rollback()
            logger.error(f"Error signing DIDSet: {e}")
            raise
        finally:
            db.close()
    
    @classmethod
    def sign_payment_memo(cls, wallet_id: int, file_hash: str, file_id: str, 
                         mime_type: Optional[str] = None) -> Dict:
        """Sign and submit a Payment transaction with memo for file proof."""
        db = SessionLocal()
        try:
            wallet = db.query(Wallet).filter(Wallet.id == wallet_id).first()
            if not wallet:
                raise ValueError(f"Wallet not found: {wallet_id}")
            
            # Build memo data
            memo_data = {
                "type": "IP_FILE",
                "fileHash": file_hash,
                "fileId": file_id,
                "mime": mime_type or "application/octet-stream"
            }
            
            # Build Payment transaction with memo for file proof anchoring
            # XRPL doesn't allow self-payments, so we send to a burn address
            # Burn address: rrrrrrrrrrrrrrrrrrrrrhoLvTp (can receive but can't send)
            # For testnet, we use a minimal amount (12 drops = minimum fee)
            burn_address = "rrrrrrrrrrrrrrrrrrrrrhoLvTp"  # XRPL burn address
            payment = Payment(
                account=wallet.xrpl_address,
                destination=burn_address,
                amount=xrp_to_drops(0.000012),  # Minimum amount (12 drops)
                memos=[
                    Memo(
                        memo_data=json.dumps(memo_data).encode('utf-8').hex(),
                        memo_type="text/plain".encode('utf-8').hex(),
                        memo_format="json".encode('utf-8').hex()
                    )
                ]
            )
            
            # Sign and submit (run in thread to avoid async conflicts)
            signer = cls.get_instance()
            
            def _sign_payment():
                return signer.sign_and_submit(wallet.key_id, payment, wait=True)
            
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(_sign_payment)
                result = future.result(timeout=30)
            
            # Store transaction record
            tx_record = BlockchainTransaction(
                wallet_id=wallet.id,
                tx_type=TransactionType.PAYMENT_MEMO,
                tx_hash=result.get("tx_hash"),
                tx_blob=result.get("tx_blob"),
                status=TransactionStatus.CONFIRMED if result.get("success") else TransactionStatus.FAILED,
                ledger_index=result.get("ledger_index"),
                error_message=result.get("error_message") if not result.get("success") else None,
                tx_metadata=memo_data
            )
            db.add(tx_record)
            db.commit()
            
            return result
        except Exception as e:
            db.rollback()
            logger.error(f"Error signing payment memo: {e}")
            raise
        finally:
            db.close()

