# Technical Model: Wallet Management & XRPL DID Integration

## 1. Wallet Management Model

### 1.1 Core Principles

- **One XRPL org wallet per organization**, controlled by the platform
- **Private keys never leave Key Vault Service** (self-hosted)
- **Application and DB only see wallet addresses and key IDs**, never raw seeds
- **All XRPL transactions** are built in backend, sent to Signer Service, then submitted to self-hosted `rippled` node

### 1.2 Key Hierarchy

```
Platform Master Secret (offline)
  └── Used to encrypt/decrypt vault data
  └── Never used for signing XRPL transactions

Org Wallet Keys (one per organization)
  ├── Ed25519 keypair (XRPL recommended)
  ├── Seed (encrypted in vault)
  ├── Public Key
  └── XRPL Address
```

### 1.3 Key Generation Flow

1. Super Admin creates new Organization
2. Backend calls Key Vault Service:
   - Generate secure random seed using `xrpl-py` Wallet.create()
   - Derive Ed25519 keypair
   - Encrypt seed using AES-256-GCM with vault master key
   - Store encrypted seed + metadata in vault database
3. Vault returns:
   - `key_id` (internal identifier: `org_{org_id}_master`)
   - `public_key`
   - `xrpl_address`
4. Backend inserts into Postgres `wallets` table:
   - `org_id`, `xrpl_address`, `key_id`, `type=ORG_MASTER`, `status=ACTIVE`

### 1.4 Storage and Backup

**Key Vault Service** (self-hosted):
- Runs on hardened internal host
- Own encrypted PostgreSQL database
- Encryption at rest: AES-256-GCM
- Master key stored in secure file location (`/secure/vault/master.key`)

**Backups**:
- Nightly full backup + incremental backups of:
  - Vault database (encrypted seeds)
  - Application PostgreSQL database
- Backups encrypted with separate backup key
- Stored on offline/cold storage

**Recovery**:
- Rebuild server
- Restore vault DB and Postgres from backups
- Load vault master key from offline location
- All org wallet keys become usable again

### 1.5 Signing Model (Signer Service)

**Transaction Flow**:
1. Signer Service receives request:
   ```json
   {
     "wallet_key_id": "org_123_master",
     "transaction": {
       "TransactionType": "DIDSet",
       "Account": "r...",
       ...
     }
   }
   ```

2. Signer Service steps:
   - Fetch encrypted seed from Vault by `wallet_key_id`
   - Decrypt seed in memory only
   - Use `xrpl-py` to:
     - Autofill fields (Fee, Sequence, LastLedgerSequence)
     - Sign transaction JSON with seed
   - Discard seed from memory immediately
   - Return signed blob to backend or submit directly to `rippled`

**Security Rules**:
- Only internal services may call Signer
- Only allowed transaction types: DIDSet, Payment (self-payment with memo)
- Per-org and global rate limiting (to be implemented)

### 1.6 Wallet Query Model

All reading done against **self-hosted `rippled` node**:
- Periodic job per org wallet:
  - `account_info` for balance and sequence
  - `account_objects` for DID entries, NFTs, other owned objects
- Results persisted in `wallet_snapshots` for dashboards

## 2. XRPL DID Integration Model

### 2.1 Identity Model

- **One DID per org wallet**
- **DID controller** is the org wallet address itself
- **IP items and NFTs** reference this DID

DID stored as **DID ledger entry**, modified via **DIDSet** transaction.

### 2.2 What Goes On-Chain in the DID

For each organization, store:

1. **DIDDocument** field:
   - W3C DID document encoded as binary then hex string
   - Contains:
     - `id`: `did:xrpl:{network}:{account}`
     - `verificationMethod` with org public key
     - `service` entry pointing to HTTPS endpoint

2. **URI** field:
   - Short pointer: `https://ip-platform.example.com/did/{address}/v1`

3. **Data** field (optional):
   - Binary payload for IP proof summary
   - Can contain batch Merkle roots (Pattern B)

### 2.3 File-Specific Proofs

**Pattern A: Payment with Memo per file** (Current Implementation - MVP)

1. Build `Payment` transaction:
   - `Account` = org wallet
   - `Destination` = same org wallet
   - `Amount` = 1 drop (minimal)
   - `Memos` array containing JSON:
     ```json
     {
       "type": "IP_FILE",
       "fileHash": "<sha256>",
       "fileId": "<internal-id>",
       "mime": "application/pdf"
     }
     ```

2. Sign and submit via Signer Service
3. Store transaction hash + file hash in Postgres

**Pattern B: DIDSet per batch** (Future Enhancement)

1. Batch several file hashes in time window
2. Compute Merkle root
3. Put payload in DID `Data` field
4. Send DIDSet transaction
5. Store `batchId`, `merkleRoot`, and `did_tx_hash` with each file + Merkle proof

### 2.4 Upload Workflow

1. User uploads file in portal
2. Backend:
   - Stores encrypted file on disk
   - Computes SHA-256 hash of original file
   - Inserts record into `ip_items` table
3. Blockchain anchoring:
   - Build Payment with Memo (Pattern A)
4. Backend sends transaction JSON to Signer Service
5. Signer Service signs and submits to `rippled`
6. After confirmation, store:
   - `tx_hash`
   - `ledger_index`
   - `anchoring_type` (PAYMENT_MEMO)
7. Certificate generator reads data and renders PDF with:
   - File hash
   - Upload timestamp
   - Org DID
   - XRPL transaction ID
   - Link to ledger explorer

## 3. Technology Stack

### Backend
- **Python 3.9+** with FastAPI
- **xrpl-py 2.1.0+** for XRPL integration
- **PostgreSQL** for relational data
- **SQLAlchemy** for ORM
- **Alembic** for migrations

### Cryptography
- **cryptography** library (AES-256-GCM)
- **xrpl-py** for Ed25519 key generation and signing

### XRPL Node
- **Self-hosted `rippled` node**
- JSON-RPC API for all XRPL operations

## 4. Security Considerations

✅ **Self-hosted**: No external KMS or custody dependencies  
✅ **Encrypted storage**: All seeds encrypted at rest  
✅ **In-memory only**: Seeds decrypted only during signing  
✅ **Standard XRPL**: Uses official DID ledger entry and DIDSet transaction  
✅ **Clean separation**: Wallet management, DID identity, and file proofs are separate components  

## 5. Compliance with PRD

✅ **One master wallet per organization** - Implemented  
✅ **Platform custodies all private keys** - Key Vault Service  
✅ **Platform pays all XRPL reserve requirements** - Automatic funding  
✅ **Fully automated transactions** - Signer Service  
✅ **Wallet recovery mechanism** - Backup and restore process  
✅ **DID integration** - Full DIDSet and DID ledger entry support  
✅ **File proof anchoring** - Payment with Memo pattern  

