#!/bin/bash
# Run React frontend development server

echo "Starting IP Protection Platform Frontend..."
echo "Make sure backend is running on http://localhost:8000"
echo ""

cd "$(dirname "$0")/frontend"
npm run dev

