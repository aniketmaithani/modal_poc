#!/bin/bash

# Modal Inference API - Project Setup Script
# This script sets up the complete project structure and dependencies

set -e

echo "🚀 Setting up Modal Inference API..."

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python 3 is not installed. Please install Python 3.9 or higher.${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Python 3 found${NC}"

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
    echo -e "${GREEN}✓ Virtual environment created${NC}"
else
    echo -e "${YELLOW}⚠ Virtual environment already exists${NC}"
fi

# Activate virtual environment
echo "🔌 Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "⬆️  Upgrading pip..."
pip install --upgrade pip > /dev/null 2>&1

# Install dependencies
echo "📥 Installing dependencies..."
pip install -r requirements.txt

echo -e "${GREEN}✓ Dependencies installed${NC}"

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "🔐 Creating .env file from template..."
    cp .env.example .env
    echo -e "${YELLOW}⚠ Please update .env file with your configuration${NC}"
else
    echo -e "${YELLOW}⚠ .env file already exists${NC}"
fi

# Check if Modal is configured
echo "🔍 Checking Modal CLI configuration..."
if ! command -v modal &> /dev/null; then
    echo -e "${RED}❌ Modal CLI not found. Installing...${NC}"
    pip install modal
fi

# Check Modal authentication
if modal token set --help &> /dev/null; then
    echo -e "${GREEN}✓ Modal CLI is ready${NC}"
    echo ""
    echo "To authenticate with Modal, run:"
    echo -e "${YELLOW}  modal token new${NC}"
    echo ""
else
    echo -e "${RED}❌ Modal CLI installation issue${NC}"
fi

# Create necessary directories
echo "📁 Creating directory structure..."
mkdir -p logs
mkdir -p data/samples
mkdir -p tests

echo -e "${GREEN}✓ Directory structure created${NC}"

# Generate JWT secret if not exists
if ! grep -q "JWT_SECRET_KEY" .env 2>/dev/null || [ "$(grep JWT_SECRET_KEY .env | cut -d'=' -f2)" = "your-secret-key-change-this" ]; then
    echo "🔑 Generating JWT secret key..."
    JWT_SECRET=$(python3 -c "import secrets; print(secrets.token_urlsafe(32))")
    sed -i.bak "s|JWT_SECRET_KEY=.*|JWT_SECRET_KEY=${JWT_SECRET}|" .env
    rm -f .env.bak
    echo -e "${GREEN}✓ JWT secret key generated${NC}"
fi

echo ""
echo -e "${GREEN}✅ Setup complete!${NC}"
echo ""
echo "Next steps:"
echo "1. Activate virtual environment: ${YELLOW}source venv/bin/activate${NC}"
echo "2. Update .env with your configuration"
echo "3. Authenticate with Modal: ${YELLOW}modal token new${NC}"
echo "4. Deploy to Modal: ${YELLOW}./deploy.sh${NC}"
echo "5. Run tests: ${YELLOW}python -m pytest tests/${NC}"
echo ""
echo "For local development:"
echo "  ${YELLOW}modal serve src/modal_app.py${NC}"
echo ""
