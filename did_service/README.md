# XRPL DID Integration Service

## Overview

The DID Service manages XRPL DID (Decentralized Identifier) operations for organizations and file proof anchoring.

## DID Model

Each organization has:
- **One DID**: `did:xrpl:{network}:{wallet_address}`
- **DID Document**: W3C-compliant DID document with verification methods
- **Service Endpoint**: Points to platform API for richer metadata

## File Proof Anchoring

Two patterns supported:

### Pattern A: Payment with Memo (Current Implementation)
- Each file gets a Payment transaction with memo containing file hash
- Simple, fast, easy to verify
- Good for MVP

### Pattern B: DIDSet with Batch (Future)
- Batch multiple files into Merkle tree
- Update DID data field with Merkle root
- More cost-effective for many files

## Usage

```python
from did_service import DIDService

# Create DID for organization
did = DIDService.create_org_did(
    org_id=1,
    org_name="My Org",
    service_endpoint="https://platform.com/did/..."
)

# Get organization DID
did_info = DIDService.get_org_did(org_id=1)

# Anchor file proof
proof = DIDService.anchor_file_proof(
    wallet_id=1,
    file_hash="sha256_hash",
    file_id="file_123",
    mime_type="application/pdf"
)
```

## DID Document Structure

```json
{
  "@context": ["https://www.w3.org/ns/did/v1"],
  "id": "did:xrpl:testnet:r...",
  "verificationMethod": [{
    "id": "#org-key-1",
    "type": "Ed25519VerificationKey2018",
    "controller": "did:xrpl:testnet:r...",
    "publicKeyMultibase": "..."
  }],
  "service": [{
    "id": "#ip-cert-service",
    "type": "IPProofService",
    "serviceEndpoint": "https://..."
  }]
}
```

