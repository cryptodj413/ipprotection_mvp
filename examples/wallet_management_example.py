"""Example: Wallet Management Workflow."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from wallet_service import WalletService
from did_service import DIDService
from database.session import SessionLocal
from database.models import Organization
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def example_create_org_with_wallet():
    """Example: Create organization and set up wallet + DID."""
    db = SessionLocal()
    try:
        # 1. Create organization
        org = Organization(name="Example Corp")
        db.add(org)
        db.commit()
        db.refresh(org)
        logger.info(f"Created organization: {org.id} - {org.name}")
        
        # 2. Create wallet for organization
        wallet = WalletService.create_org_wallet(org_id=org.id, org_name=org.name)
        logger.info(f"Created wallet: {wallet}")
        
        # 3. Get wallet info
        wallet_info = WalletService.get_wallet_info(wallet["wallet_id"])
        logger.info(f"Wallet info: {wallet_info}")
        
        # 4. Create DID for organization
        did = DIDService.create_org_did(
            org_id=org.id,
            org_name=org.name,
            service_endpoint=f"https://ip-platform.example.com/did/{wallet['xrpl_address']}"
        )
        logger.info(f"Created DID: {did['did_id']}")
        
        # 5. Get DID info
        did_info = DIDService.get_org_did(org_id=org.id)
        logger.info(f"DID info: {did_info}")
        
        return {
            "org_id": org.id,
            "wallet": wallet,
            "did": did
        }
    except Exception as e:
        db.rollback()
        logger.error(f"Error: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    example_create_org_with_wallet()

