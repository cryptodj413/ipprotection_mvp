"""Example: File Proof Anchoring Workflow."""
import sys
import os
import hashlib
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from did_service import DIDService
from database.session import SessionLocal
from database.models import Wallet, Organization
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def example_anchor_file_proof():
    """Example: Anchor file proof to blockchain."""
    db = SessionLocal()
    try:
        # 1. Get organization wallet
        org = db.query(Organization).filter(Organization.name == "Example Corp").first()
        if not org:
            logger.error("Organization not found. Run wallet_management_example.py first.")
            return
        
        wallet = db.query(Wallet).filter(Wallet.org_id == org.id).first()
        if not wallet:
            logger.error("Wallet not found for organization")
            return
        
        # 2. Simulate file upload
        file_content = b"This is a test file for IP protection"
        file_hash = hashlib.sha256(file_content).hexdigest()
        file_id = f"file_{org.id}_001"
        
        logger.info(f"File hash: {file_hash}")
        logger.info(f"File ID: {file_id}")
        
        # 3. Anchor file proof to blockchain
        proof = DIDService.anchor_file_proof(
            wallet_id=wallet.id,
            file_hash=file_hash,
            file_id=file_id,
            mime_type="text/plain"
        )
        
        if proof.get("success"):
            logger.info(f"File proof anchored successfully!")
            logger.info(f"Transaction hash: {proof.get('tx_hash')}")
            logger.info(f"Ledger index: {proof.get('ledger_index')}")
        else:
            logger.error(f"Failed to anchor proof: {proof.get('error')}")
        
        return proof
    except Exception as e:
        logger.error(f"Error: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    example_anchor_file_proof()

