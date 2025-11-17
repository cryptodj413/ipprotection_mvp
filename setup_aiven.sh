#!/bin/bash
# Setup script for Aiven PostgreSQL

set -e
set +x  # Disable debug output

echo "=========================================="
echo "IP Protection Platform - Aiven Setup"
echo "=========================================="
echo ""

# Check if .env exists
if [ ! -f .env ]; then
    echo "Creating .env file from .env.example..."
    cp .env.example .env
    echo "✅ Created .env file"
    echo ""
    echo "⚠️  IMPORTANT: Please update .env with your actual configuration:"
    echo "   - Update DATABASE_URL and VAULT_DATABASE_URL with your Aiven URI"
    echo "   - Set PLATFORM_FUNDING_WALLET_SEED"
    echo "   - Set SECRET_KEY"
    echo ""
    read -p "Press Enter after updating .env file..."
fi

# Load and check environment variables using Python
echo "Loading environment variables from .env..."
python3 << 'PYEOF'
import os
import sys
from dotenv import load_dotenv

# Load .env file
if os.path.exists('.env'):
    load_dotenv()
    database_url = os.getenv('DATABASE_URL')
    if not database_url:
        print("❌ ERROR: DATABASE_URL not set in .env file")
        sys.exit(1)
    print(f"✅ Loaded DATABASE_URL from .env")
else:
    print("❌ ERROR: .env file not found")
    print("Please create .env file from .env.example")
    sys.exit(1)
PYEOF

if [ $? -ne 0 ]; then
    exit 1
fi

echo "Testing database connection..."
python3 << 'PYEOF'
import os
import sys
import psycopg2
from urllib.parse import urlparse
from dotenv import load_dotenv

# Load .env file
load_dotenv()
database_url = os.getenv('DATABASE_URL')

if not database_url:
    print("❌ ERROR: DATABASE_URL not set")
    sys.exit(1)

try:
    parsed = urlparse(database_url)
    db_name = parsed.path[1:] if parsed.path.startswith('/') else parsed.path
    
    print(f"Connecting to: {parsed.hostname}:{parsed.port}")
    print(f"Database: {db_name}")
    
    conn = psycopg2.connect(
        host=parsed.hostname,
        port=parsed.port,
        user=parsed.username,
        password=parsed.password,
        database=db_name,
        sslmode='require'
    )
    conn.close()
    print("✅ Database connection successful!")
except Exception as e:
    print(f"❌ Database connection failed: {e}")
    sys.exit(1)
PYEOF

if [ $? -ne 0 ]; then
    echo ""
    echo "❌ Failed to connect to database. Please check your DATABASE_URL in .env"
    exit 1
fi

echo ""
echo "Running database migrations..."
# Load .env and export for alembic
export $(python3 << 'PYEOF'
import os
from dotenv import load_dotenv
load_dotenv()
# Export all env vars that start with DATABASE
for key, value in os.environ.items():
    if key.startswith('DATABASE') or key.startswith('VAULT'):
        print(f"{key}={value}")
PYEOF
)
alembic upgrade head

if [ $? -eq 0 ]; then
    echo "✅ Database migrations completed successfully!"
else
    echo "❌ Database migrations failed"
    exit 1
fi

echo ""
echo "Creating master key directory..."
mkdir -p /secure/vault
mkdir -p /secure/storage/files

if [ ! -f /secure/vault/master.key ]; then
    echo "Generating master key..."
    python3 -c "import secrets; open('/secure/vault/master.key', 'wb').write(secrets.token_bytes(32))"
    chmod 600 /secure/vault/master.key
    echo "✅ Master key generated at /secure/vault/master.key"
    echo "⚠️  IMPORTANT: Backup this key securely! It's required to decrypt vault data."
else
    echo "✅ Master key already exists"
fi

echo ""
echo "=========================================="
echo "✅ Setup completed successfully!"
echo "=========================================="
echo ""
echo "Next steps:"
echo "1. Start backend: ./run_backend.sh"
echo "2. Start frontend: ./run_frontend.sh"
echo "3. Open http://localhost:3000 in your browser"
echo ""

