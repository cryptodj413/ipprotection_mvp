# Key Vault Service

## Overview

The Key Vault Service provides secure key generation, encryption, and storage for XRPL wallet seeds.

## Security Features

- **AES-256-GCM encryption**: All seeds encrypted at rest
- **Master key**: Platform master key stored offline/secure location
- **PBKDF2 key derivation**: 100,000 iterations for key derivation
- **Never expose seeds**: Seeds only decrypted in memory during signing

## Architecture

- **Self-hosted**: No external KMS dependencies
- **Encrypted storage**: Seeds stored encrypted in PostgreSQL
- **Key rotation support**: Tracks rotation history
- **Ed25519 keys**: Uses XRPL's recommended Ed25519 algorithm

## Usage

```python
from key_vault import KeyVaultService

# Generate new org wallet
key_info = KeyVaultService.generate_org_wallet(org_id=1)

# Get seed for signing (internal use only)
seed = KeyVaultService.get_wallet_seed(key_id="org_1_master")

# Get key info without decrypting
info = KeyVaultService.get_wallet_info(key_id="org_1_master")
```

## Master Key Management

The master key should be:
- Stored in secure location (`/secure/vault/master.key`)
- Backed up to offline/cold storage
- Never committed to version control
- Rotated periodically

