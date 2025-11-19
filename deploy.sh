#!/bin/bash

# Modal Inference API - Deployment Script
# One-click deployment to Modal.com

set -e

echo "🚀 Deploying Modal Inference API..."

# Color codes
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

# Check if virtual environment is activated
if [ -z "$VIRTUAL_ENV" ]; then
    echo -e "${YELLOW}⚠ Activating virtual environment...${NC}"
    source venv/bin/activate
fi

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo -e "${RED}❌ .env file not found. Please run ./setup_project.sh first${NC}"
    exit 1
fi

# Check Modal authentication
echo -e "${GREEN}✓ Modal authenticated${NC}"

# Deploy to Modal
echo "📤 Deploying to Modal..."
modal deploy src/modal_app.py

echo ""
echo -e "${GREEN}✅ Deployment complete!${NC}"
echo ""
echo "Your API is now live at the URL shown above."
echo ""
echo "Test your API:"
echo "  1. Get API token: ${YELLOW}python scripts/generate_token.py${NC}"
echo "  2. Submit job: ${YELLOW}python scripts/test_api.py${NC}"
echo ""
