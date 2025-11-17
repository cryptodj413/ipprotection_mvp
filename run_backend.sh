#!/bin/bash
# Run FastAPI backend server

echo "Starting IP Protection Platform Backend..."
echo "Make sure you have:"
echo "1. PostgreSQL running"
echo "2. XRPL node accessible"
echo "3. .env file configured"
echo ""

cd "$(dirname "$0")"
python -m uvicorn api.main:app --reload --host 0.0.0.0 --port 8000

