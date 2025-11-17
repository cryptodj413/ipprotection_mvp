"""FastAPI main application."""
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from typing import Optional, List
import hashlib
import os
from pathlib import Path
import shutil

from config.settings import settings
from database.session import get_db
from database.models import Organization, Wallet, User, IPItem, BlockchainTransaction, DIDEntry
from wallet_service import WalletService
from did_service import DIDService
from key_vault import KeyVaultService
import logging

logger = logging.getLogger(__name__)

app = FastAPI(title="IP Protection Platform", version="1.0.0")

# CORS middleware for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],  # React dev servers
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Ensure file storage directory exists
os.makedirs(settings.file_storage_path, exist_ok=True)


@app.get("/")
async def root():
    """Root endpoint."""
    return {"message": "IP Protection Platform API", "version": "1.0.0"}


@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


# Organization endpoints
@app.post("/api/organizations")
def create_organization(name: str, db: Session = Depends(get_db)):
    """Create a new organization with wallet and DID."""
    try:
        # Create organization
        org = Organization(name=name)
        db.add(org)
        db.commit()
        db.refresh(org)
        
        # Create wallet
        wallet = WalletService.create_org_wallet(org_id=org.id, org_name=org.name)
        
        # Create DID (optional - skip if XRPL node not available)
        did = None
        try:
            did = DIDService.create_org_did(
                org_id=org.id,
                org_name=org.name,
                service_endpoint=f"https://ip-platform.example.com/did/{wallet['xrpl_address']}"
            )
        except Exception as e:
            logger.warning(f"DID creation failed (non-critical): {e}")
            logger.info("Organization and wallet created successfully. DID can be created later.")
        
        return {
            "organization": {
                "id": org.id,
                "name": org.name,
                "created_at": org.created_at.isoformat()
            },
            "wallet": wallet,
            "did": did
        }
    except Exception as e:
        db.rollback()
        logger.error(f"Error creating organization: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/organizations")
async def list_organizations(db: Session = Depends(get_db)):
    """List all organizations."""
    orgs = db.query(Organization).all()
    return {
        "organizations": [
            {
                "id": org.id,
                "name": org.name,
                "created_at": org.created_at.isoformat()
            }
            for org in orgs
        ]
    }


@app.get("/api/organizations/{org_id}")
async def get_organization(org_id: int, db: Session = Depends(get_db)):
    """Get organization details with wallet and DID."""
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    
    wallet = db.query(Wallet).filter(Wallet.org_id == org_id).first()
    wallet_info = None
    if wallet:
        wallet_info = WalletService.get_wallet_info(wallet.id)
    
    did_info = DIDService.get_org_did(org_id=org_id)
    
    return {
        "organization": {
            "id": org.id,
            "name": org.name,
            "created_at": org.created_at.isoformat()
        },
        "wallet": wallet_info,
        "did": did_info
    }


# File upload endpoint
@app.post("/api/organizations/{org_id}/files")
async def upload_file(
    org_id: int,
    file: UploadFile = File(...),
    project_folder: Optional[str] = Form(None),
    db: Session = Depends(get_db)
):
    """Upload a file and anchor proof to blockchain."""
    try:
        # Get organization wallet
        wallet = db.query(Wallet).filter(Wallet.org_id == org_id).first()
        if not wallet:
            raise HTTPException(status_code=404, detail="Organization wallet not found")
        
        # Read file content
        content = await file.read()
        file_size = len(content)
        
        # Check file size
        if file_size > settings.max_file_size_mb * 1024 * 1024:
            raise HTTPException(
                status_code=400,
                detail=f"File size exceeds maximum of {settings.max_file_size_mb}MB"
            )
        
        # Generate file hash
        file_hash = hashlib.sha256(content).hexdigest()
        
        # Save encrypted file (for MVP, we'll just save it, encryption can be added)
        file_path = os.path.join(settings.file_storage_path, f"{org_id}_{file_hash}.enc")
        with open(file_path, "wb") as f:
            f.write(content)  # TODO: Add AES-256 encryption
        
        # Create IP item record
        ip_item = IPItem(
            org_id=org_id,
            file_name=file.filename,
            file_path=file_path,
            file_hash=file_hash,
            file_size=file_size,
            mime_type=file.content_type,
            project_folder=project_folder,
            uploaded_by_user_id=None  # TODO: Get from auth (nullable for demo)
        )
        db.add(ip_item)
        db.commit()
        db.refresh(ip_item)
        
        # Anchor proof to blockchain
        proof = DIDService.anchor_file_proof(
            wallet_id=wallet.id,
            file_hash=file_hash,
            file_id=str(ip_item.id),
            mime_type=file.content_type
        )
        
        # Update IP item with transaction
        if proof.get("success"):
            tx = db.query(BlockchainTransaction).filter(
                BlockchainTransaction.tx_hash == proof.get("tx_hash")
            ).first()
            if tx:
                ip_item.transaction_id = tx.id
                db.commit()
        
        return {
            "file": {
                "id": ip_item.id,
                "file_name": ip_item.file_name,
                "file_hash": ip_item.file_hash,
                "file_size": ip_item.file_size,
                "mime_type": ip_item.mime_type,
                "created_at": ip_item.created_at.isoformat()
            },
            "blockchain_proof": {
                "tx_hash": proof.get("tx_hash"),
                "ledger_index": proof.get("ledger_index"),
                "status": "confirmed" if proof.get("success") else "failed"
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error uploading file: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/organizations/{org_id}/files")
async def list_files(org_id: int, db: Session = Depends(get_db)):
    """List all files for an organization."""
    files = db.query(IPItem).filter(IPItem.org_id == org_id).all()
    
    result = []
    for file_item in files:
        tx_info = None
        if file_item.transaction_id:
            tx = db.query(BlockchainTransaction).filter(
                BlockchainTransaction.id == file_item.transaction_id
            ).first()
            if tx:
                tx_info = {
                    "tx_hash": tx.tx_hash,
                    "ledger_index": tx.ledger_index,
                    "status": tx.status.value,
                    "confirmed_at": tx.confirmed_at.isoformat() if tx.confirmed_at else None
                }
        
        result.append({
            "id": file_item.id,
            "file_name": file_item.file_name,
            "file_hash": file_item.file_hash,
            "file_size": file_item.file_size,
            "mime_type": file_item.mime_type,
            "project_folder": file_item.project_folder,
            "created_at": file_item.created_at.isoformat(),
            "blockchain_proof": tx_info
        })
    
    return {"files": result}


@app.get("/api/organizations/{org_id}/files/{file_id}")
async def get_file_details(org_id: int, file_id: int, db: Session = Depends(get_db)):
    """Get file details with blockchain proof."""
    file_item = db.query(IPItem).filter(
        IPItem.id == file_id,
        IPItem.org_id == org_id
    ).first()
    
    if not file_item:
        raise HTTPException(status_code=404, detail="File not found")
    
    tx_info = None
    if file_item.transaction_id:
        tx = db.query(BlockchainTransaction).filter(
            BlockchainTransaction.id == file_item.transaction_id
        ).first()
        if tx:
            tx_info = {
                "tx_hash": tx.tx_hash,
                "ledger_index": tx.ledger_index,
                "status": tx.status.value,
                "confirmed_at": tx.confirmed_at.isoformat() if tx.confirmed_at else None,
                "metadata": tx.tx_metadata
            }
    
    # Get DID info
    did_info = DIDService.get_org_did(org_id=org_id)
    
    return {
        "file": {
            "id": file_item.id,
            "file_name": file_item.file_name,
            "file_hash": file_item.file_hash,
            "file_size": file_item.file_size,
            "mime_type": file_item.mime_type,
            "project_folder": file_item.project_folder,
            "created_at": file_item.created_at.isoformat()
        },
        "blockchain_proof": tx_info,
        "did": did_info
    }


# Wallet sync endpoint
@app.post("/api/organizations/{org_id}/wallet/sync")
async def sync_wallet(org_id: int, db: Session = Depends(get_db)):
    """Sync wallet balance from XRPL."""
    wallet = db.query(Wallet).filter(Wallet.org_id == org_id).first()
    if not wallet:
        raise HTTPException(status_code=404, detail="Wallet not found")
    
    try:
        result = WalletService.sync_wallet_balance(wallet.id)
        return result
    except Exception as e:
        logger.error(f"Error syncing wallet: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

