# Quick Start Guide

## Prerequisites

- Python 3.9+
- Aiven PostgreSQL service (or local PostgreSQL)
- Self-hosted XRPL node (`rippled`) or testnet access
- Redis (for queues, optional for MVP)

## Installation

1. **Clone and setup**:
```bash
cd /home/dev/xrpl/ipprotection
python setup.py
```

2. **Install dependencies**:
```bash
pip install -r requirements.txt
```

3. **Configure environment**:
```bash
cp .env.example .env
# Edit .env with your Aiven PostgreSQL URI and other settings
```

4. **Set up databases (Aiven PostgreSQL)**:
```bash
# Automated setup script (recommended)
chmod +x setup_aiven.sh
./setup_aiven.sh
```

Or manually:
```bash
# Update .env with your Aiven PostgreSQL URI:
# DATABASE_URL=postgres://user:pass@host:port/db?sslmode=require
# VAULT_DATABASE_URL=postgres://user:pass@host:port/db?sslmode=require

# Run migrations
alembic upgrade head
```

5. **Generate master key** (if not exists):
```bash
# The vault will auto-generate on first use, or create manually:
mkdir -p /secure/vault
python -c "import secrets; open('/secure/vault/master.key', 'wb').write(secrets.token_bytes(32))"
chmod 600 /secure/vault/master.key
```

## Configuration

Edit `.env` with your settings:

```env
# Database - Aiven PostgreSQL
DATABASE_URL=postgres://avnadmin:AVNS_xxx@pg-xxx.g.aivencloud.com:12820/defaultdb?sslmode=require
VAULT_DATABASE_URL=postgres://avnadmin:AVNS_xxx@pg-xxx.g.aivencloud.com:12820/defaultdb?sslmode=require

# XRPL
XRPL_NODE_URL=ws://localhost:6006
XRPL_NODE_HTTP_URL=http://localhost:5005
XRPL_NETWORK=testnet
PLATFORM_FUNDING_WALLET_SEED=sn...  # Your funding wallet seed

# File Storage
FILE_STORAGE_PATH=/secure/storage/files
```

## Testing the Implementation

### 1. Test Wallet Creation

```bash
python examples/wallet_management_example.py
```

This will:
- Create an organization
- Generate a wallet
- Fund the wallet
- Create a DID

### 2. Test File Proof Anchoring

```bash
python examples/file_proof_example.py
```

This will:
- Find the organization wallet
- Generate a file hash
- Anchor the proof to XRPL blockchain

## Architecture Overview

```
┌─────────────────┐
│   FastAPI App   │
└────────┬────────┘
         │
    ┌────┴────┐
    │         │
┌───▼───┐ ┌──▼──────┐
│Wallet │ │   DID   │
│Service│ │ Service │
└───┬───┘ └──┬──────┘
    │        │
┌───▼────────▼───┐
│ Signer Service │
└───┬────────────┘
    │
┌───▼────────┐
│ Key Vault  │
└────────────┘
    │
┌───▼────────┐
│ PostgreSQL │
└────────────┘
```

## Key Components

### Key Vault Service
- Generates and stores encrypted wallet seeds
- Master key stored offline
- AES-256-GCM encryption

### Wallet Service
- Creates organization wallets
- Funds wallets automatically
- Syncs balance and sequence

### Signer Service
- Signs XRPL transactions
- Submits to XRPL node
- Tracks transaction status

### DID Service
- Creates DIDs for organizations
- Anchors file proofs to blockchain
- Manages DID documents

## Next Steps

1. **Integrate with main API**: Connect these services to your FastAPI application
2. **Add file upload**: Implement file upload endpoint with encryption
3. **Add authentication**: Implement user authentication and authorization
4. **Add frontend**: Build React/Vue.js frontend
5. **Deploy**: Set up production environment

## Troubleshooting

### Wallet funding fails
- Check `PLATFORM_FUNDING_WALLET_SEED` is correct
- Ensure funding wallet has sufficient XRP
- Verify XRPL node connectivity

### Key vault errors
- Check master key file exists and is readable
- Verify vault database is accessible
- Check file permissions on `/secure/vault/`

### DID creation fails
- Verify wallet is funded
- Check XRPL node is synced
- Review transaction error messages

## Support

For issues or questions:
1. Check `TECHNICAL_MODEL.md` for architecture details
2. Review `TIMELINE_AND_RISKS.md` for implementation guidance
3. Check service-specific README files

