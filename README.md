# IP Protection Platform using XRPL

A Web2-friendly platform that leverages XRPL's DID feature to create immutable proof-of-creation timestamps for intellectual property.

## Architecture Overview

### Stack
- **Database**: PostgreSQL (Aiven.io or self-hosted)
- **Key Vault**: Self-hosted encrypted key storage service
- **XRPL Node**: Self-hosted `rippled` node or testnet
- **Backend**: Python (FastAPI) with xrpl-py
- **Frontend**: React

### Core Components

1. **Key Vault Service**: Secure key generation, encryption, and storage
2. **Wallet Management**: Org wallet generation, funding, querying
3. **Signer Service**: Transaction signing without exposing keys
4. **XRPL DID Integration**: DID ledger entries and file proof anchoring
5. **File Management**: Upload, encryption, and blockchain anchoring

## Project Structure

```
ipprotection/
├── key_vault/          # Key Vault Service
├── wallet_service/     # Wallet Management Service
├── signer_service/     # Transaction Signing Service
├── did_service/        # XRPL DID Integration
├── api/                # Main API (FastAPI)
├── database/           # Database schemas and migrations
├── config/             # Configuration files
└── requirements.txt    # Python dependencies
```

## Quick Setup

1. Install dependencies: `pip install -r requirements.txt`
2. Configure environment variables (see `.env.example`)
3. For Aiven PostgreSQL: `./setup_aiven.sh`
4. Or manually: `alembic upgrade head`
5. Start backend: `./run_backend.sh`
6. Start frontend: `cd frontend && npm install && npm run dev`

## Documentation

- **[QUICK_START.md](QUICK_START.md)** - Quick start guide
- **[AIVEN_SETUP.md](AIVEN_SETUP.md)** - Aiven PostgreSQL setup guide
- **[DEMO_GUIDE.md](DEMO_GUIDE.md)** - Demo flow guide
- **[TECHNICAL_MODEL.md](TECHNICAL_MODEL.md)** - Technical architecture

