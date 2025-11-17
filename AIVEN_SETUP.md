# Aiven PostgreSQL Setup Guide

This guide will help you set up the IP Protection Platform using Aiven PostgreSQL.

## Prerequisites

1. An Aiven account (sign up at https://aiven.io)
2. A PostgreSQL service created in Aiven
3. Your Aiven PostgreSQL connection URI

## Getting Your Aiven Connection URI

1. Log in to your Aiven account
2. Select your PostgreSQL service
3. Go to the "Overview" tab
4. Find the "Connection information" section
5. Copy the "Service URI" (it looks like: `postgres://avnadmin:password@host:port/database?sslmode=require`)

## Setup Steps

### 1. Update Environment Configuration

Edit the `.env` file (or create from `.env.example`):

```bash
cp .env.example .env
nano .env  # or use your preferred editor
```

Update these lines with your Aiven PostgreSQL URI:

```env
DATABASE_URL=postgres://avnadmin:YOUR_PASSWORD@YOUR_HOST:YOUR_PORT/defaultdb?sslmode=require
VAULT_DATABASE_URL=postgres://avnadmin:YOUR_PASSWORD@YOUR_HOST:YOUR_PORT/defaultdb?sslmode=require
```

**Note:** We use the same database for both the application and vault. They use different tables, so there's no conflict.

### 2. Run Automated Setup

```bash
chmod +x setup_aiven.sh
./setup_aiven.sh
```

This script will:
- Test the database connection
- Run database migrations
- Create necessary directories
- Generate the master key (if it doesn't exist)

### 3. Manual Setup (Alternative)

If you prefer to set up manually:

```bash
# Test connection
python3 -c "
import psycopg2
from urllib.parse import urlparse
import os
from dotenv import load_dotenv

load_dotenv()
uri = os.getenv('DATABASE_URL')
parsed = urlparse(uri)
conn = psycopg2.connect(
    host=parsed.hostname,
    port=parsed.port,
    user=parsed.username,
    password=parsed.password,
    database=parsed.path[1:],
    sslmode='require'
)
print('✅ Connection successful!')
conn.close()
"

# Run migrations
alembic upgrade head

# Create directories
mkdir -p /secure/vault
mkdir -p /secure/storage/files

# Generate master key
python3 -c "import secrets; open('/secure/vault/master.key', 'wb').write(secrets.token_bytes(32))"
chmod 600 /secure/vault/master.key
```

## Database Structure

The platform uses two sets of tables in the same database:

### Application Tables (managed by Alembic)
- `organizations`
- `users`
- `wallets`
- `did_entries`
- `blockchain_transactions`
- `ip_items`
- `audit_logs`

### Vault Tables (managed by Key Vault Service)
- `vault_keys`

## SSL/TLS Connection

Aiven PostgreSQL requires SSL connections. The connection string includes `?sslmode=require` which ensures:
- Encrypted connection to the database
- Server certificate validation
- Secure data transmission

## Troubleshooting

### Connection Issues

**Error: "connection refused"**
- Check your Aiven service is running
- Verify the host and port in your connection URI
- Check firewall rules allow connections from your IP

**Error: "SSL connection required"**
- Ensure `?sslmode=require` is in your connection URI
- Aiven requires SSL for all connections

**Error: "authentication failed"**
- Verify your username and password
- Check if your Aiven service credentials are correct
- Password may have special characters - ensure proper URL encoding

### Migration Issues

**Error: "relation already exists"**
- Tables may already exist from a previous setup
- You can reset: `alembic downgrade base && alembic upgrade head`
- ⚠️ This will delete all data!

**Error: "no such table"**
- Run migrations: `alembic upgrade head`
- Check database connection is working

### Testing Connection

Test your connection with:

```bash
python3 << EOF
import psycopg2
from urllib.parse import urlparse
import os
from dotenv import load_dotenv

load_dotenv()
uri = os.getenv('DATABASE_URL')
parsed = urlparse(uri)

try:
    conn = psycopg2.connect(
        host=parsed.hostname,
        port=parsed.port,
        user=parsed.username,
        password=parsed.password,
        database=parsed.path[1:] if parsed.path.startswith('/') else parsed.path,
        sslmode='require'
    )
    cur = conn.cursor()
    cur.execute("SELECT version();")
    version = cur.fetchone()
    print(f"✅ Connected successfully!")
    print(f"PostgreSQL version: {version[0]}")
    cur.close()
    conn.close()
except Exception as e:
    print(f"❌ Connection failed: {e}")
EOF
```

## Security Best Practices

1. **Never commit `.env` file** - It contains sensitive credentials
2. **Backup master key** - Store `/secure/vault/master.key` securely offline
3. **Use environment variables** - Don't hardcode credentials
4. **Rotate credentials** - Regularly update Aiven service passwords
5. **Restrict IP access** - Configure Aiven firewall rules to allow only your server IPs

## Aiven Service Management

### Creating Additional Databases (Optional)

If you want separate databases:

1. In Aiven console, go to your PostgreSQL service
2. Use the "Databases" tab to create new databases
3. Update `VAULT_DATABASE_URL` to point to the new database

### Monitoring

- Use Aiven's built-in monitoring dashboard
- Set up alerts for connection issues
- Monitor database size and performance

### Backups

- Aiven provides automatic backups
- Configure backup retention in Aiven console
- Test restore procedures regularly

## Next Steps

After successful setup:

1. Start the backend: `./run_backend.sh`
2. Start the frontend: `cd frontend && npm install && npm run dev`
3. Open http://localhost:3000 in your browser
4. Create your first organization!

## Support

- Aiven Documentation: https://docs.aiven.io/
- Aiven Support: Available in your Aiven console
- Project Issues: Check the project repository

