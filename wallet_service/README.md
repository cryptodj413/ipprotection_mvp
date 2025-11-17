# Wallet Management Service

## Overview

The Wallet Management Service handles all XRPL wallet operations including:
- Wallet generation (via Key Vault)
- Wallet funding from platform account
- Balance and sequence synchronization
- Wallet querying and status management

## Usage

```python
from wallet_service import WalletService

# Create wallet for organization
wallet = WalletService.create_org_wallet(org_id=1, org_name="My Org")

# Get wallet info
info = WalletService.get_wallet_info(wallet_id=1)

# Sync balance from XRPL
balance = WalletService.sync_wallet_balance(wallet_id=1)
```

## Architecture

- **One wallet per organization**: Each organization gets a single master wallet
- **Automatic funding**: Wallets are automatically funded from platform funding wallet
- **Status tracking**: Wallets have status (ACTIVE, FUNDING, ERROR, INACTIVE)
- **Periodic sync**: Wallet balances and sequences are synced from XRPL ledger

