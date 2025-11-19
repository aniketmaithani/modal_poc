.PHONY: help setup install test deploy clean lint format token samples serve logs

# Default target
help:
	@echo "Modal Inference API - Available Commands:"
	@echo ""
	@echo "  make setup       - Initial project setup"
	@echo "  make install     - Install dependencies"
	@echo "  make deploy      - Deploy to Modal"
	@echo "  make serve       - Serve locally (dev mode)"
	@echo "  make test        - Run tests"
	@echo "  make token       - Generate JWT token"
	@echo "  make samples     - Generate sample data"
	@echo "  make lint        - Run linters"
	@echo "  make format      - Format code"
	@echo "  make logs        - View logs"
	@echo "  make clean       - Clean temporary files"
	@echo ""

# Initial setup
setup:
	@echo "🚀 Setting up project..."
	./setup_project.sh

# Install dependencies only
install:
	@echo "📥 Installing dependencies..."
	pip install -r requirements.txt

# Deploy to Modal
deploy:
	@echo "🚀 Deploying to Modal..."
	./deploy.sh

# Serve locally (requires Modal setup)
serve:
	@echo "🔥 Starting local development server..."
	modal serve src/modal_app.py

# Run tests
test:
	@echo "🧪 Running tests..."
	pytest tests/ -v --tb=short

# Generate JWT token
token:
	@echo "🔑 Generating JWT token..."
	python scripts/generate_token.py

# Generate sample data
samples:
	@echo "🎲 Generating sample data..."
	python scripts/create_samples.py

# Lint code
lint:
	@echo "🔍 Linting code..."
	flake8 src/ scripts/ tests/ --max-line-length=100 --extend-ignore=E203,W503

# Format code
format:
	@echo "✨ Formatting code..."
	black src/ scripts/ tests/

# View logs
logs:
	@echo "📋 Viewing logs..."
	@if [ -f logs/api.log ]; then \
		tail -f logs/api.log | jq . 2>/dev/null || tail -f logs/api.log; \
	else \
		echo "No log file found. Run the API first."; \
	fi

# Clean temporary files
clean:
	@echo "🧹 Cleaning temporary files..."
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	find . -type f -name "*.pyo" -delete 2>/dev/null || true
	find . -type f -name "*.log" -delete 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	@echo "✓ Cleaned"

# Quick test (submit and check)
quick-test:
	@echo "⚡ Running quick API test..."
	python scripts/test_api.py

# Check Modal status
status:
	@echo "📊 Checking Modal status..."
	modal app list | grep prompt-inference-api || echo "App not found"

# View Modal logs
modal-logs:
	@echo "📋 Viewing Modal logs..."
	modal logs prompt-inference-api

# Check configuration
config:
	@echo "⚙️  Configuration:"
	@echo ""
	@if [ -f .env ]; then \
		echo "Environment: $$(grep ENVIRONMENT .env | cut -d'=' -f2)"; \
		echo "GPU Type: $$(grep MODAL_GPU_TYPE .env | cut -d'=' -f2)"; \
		echo "Models: $$(grep SUPPORTED_MODELS .env | cut -d'=' -f2)"; \
		echo "Log Level: $$(grep LOG_LEVEL .env | cut -d'=' -f2)"; \
	else \
		echo ".env file not found. Run 'make setup' first."; \
	fi

# Development setup (all in one)
dev-setup: setup samples
	@echo ""
	@echo "✅ Development environment ready!"
	@echo ""
	@echo "Next steps:"
	@echo "  1. Update .env with your settings"
	@echo "  2. Run: modal token new"
	@echo "  3. Run: make deploy"
	@echo ""

# Production deployment (with checks)
prod-deploy:
	@echo "🚨 Production Deployment"
	@echo ""
	@read -p "Have you updated .env with production settings? (y/n) " confirm; \
	if [ "$$confirm" != "y" ]; then \
		echo "❌ Deployment cancelled. Update .env first."; \
		exit 1; \
	fi
	@read -p "Have you changed the admin password? (y/n) " confirm; \
	if [ "$$confirm" != "y" ]; then \
		echo "❌ Deployment cancelled. Change admin password first."; \
		exit 1; \
	fi
	@echo "✓ Checks passed. Deploying..."
	./deploy.sh

# Show all environment variables
env:
	@echo "📝 Environment Variables:"
	@echo ""
	@cat .env 2>/dev/null || echo ".env file not found"

# Backup configuration
backup:
	@echo "💾 Backing up configuration..."
	@mkdir -p backups
	@cp .env backups/.env.$$(date +%Y%m%d_%H%M%S)
	@echo "✓ Backup created in backups/"

# Restore latest backup
restore:
	@echo "♻️  Restoring latest backup..."
	@latest=$$(ls -t backups/.env.* 2>/dev/null | head -1); \
	if [ -n "$$latest" ]; then \
		cp "$$latest" .env; \
		echo "✓ Restored from $$latest"; \
	else \
		echo "❌ No backups found"; \
	fi

# Update dependencies
update-deps:
	@echo "⬆️  Updating dependencies..."
	pip install --upgrade pip
	pip list --outdated
	@echo ""
	@read -p "Update all packages? (y/n) " confirm; \
	if [ "$$confirm" = "y" ]; then \
		pip install --upgrade -r requirements.txt; \
		pip freeze > requirements.txt; \
		echo "✓ Dependencies updated"; \
	fi
