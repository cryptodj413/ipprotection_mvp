# Transaction Signing Service

## Overview

The Signer Service handles all XRPL transaction signing operations. It retrieves keys from the Key Vault, signs transactions, and submits them to the XRPL network.

## Security

- **No key exposure**: Keys never leave the signing service
- **In-memory only**: Seeds decrypted only during signing, immediately discarded
- **Transaction validation**: Only allowed transaction types can be signed
- **Rate limiting**: Per-org and global rate limiting (to be implemented)

## Supported Transactions

- **DIDSet**: Create/update DID ledger entries
- **Payment (with Memo)**: Anchor file proofs to blockchain

## Usage

```python
from signer_service import SignerService

# Sign DIDSet transaction
result = SignerService.sign_didset(
    wallet_id=1,
    did_document={"@context": ["https://www.w3.org/ns/did/v1"], ...},
    uri="https://example.com/did/v1"
)

# Sign Payment with Memo for file proof
result = SignerService.sign_payment_memo(
    wallet_id=1,
    file_hash="abc123...",
    file_id="file_123",
    mime_type="application/pdf"
)
```

## Transaction Flow

1. Service receives transaction request
2. Retrieves encrypted seed from Key Vault
3. Decrypts seed in memory
4. Signs transaction using xrpl-py
5. Submits to XRPL node
6. Discards seed from memory
7. Stores transaction record in database

