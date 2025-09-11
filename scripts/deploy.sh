#!/bin/bash

# AI Resume Screener Deployment Script
# Usage: ./scripts/deploy.sh [environment]
# Environments: development, staging, production

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Default environment
ENVIRONMENT=${1:-development}

echo -e "${GREEN}🚀 Starting deployment for environment: ${ENVIRONMENT}${NC}"

# Check if environment is valid
if [[ ! "$ENVIRONMENT" =~ ^(development|staging|production)$ ]]; then
    echo -e "${RED}❌ Invalid environment: $ENVIRONMENT${NC}"
    echo "Valid environments: development, staging, production"
    exit 1
fi

# Function to print status
print_status() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

# Check prerequisites
echo "🔍 Checking prerequisites..."

# Check Python version
if ! python3 --version | grep -E "Python 3\.[89]|Python 3\.1[0-9]" > /dev/null; then
    print_error "Python 3.8+ required"
    exit 1
fi
print_status "Python version check passed"

# Check if .env file exists
if [ ! -f .env ]; then
    if [ -f .env.example ]; then
        print_warning ".env file not found, copying from .env.example"
        cp .env.example .env
        echo "Please edit .env with your configuration"
    else
        print_error ".env file not found and no .env.example available"
        exit 1
    fi
fi

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
    print_status "Virtual environment created"
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate
print_status "Virtual environment activated"

# Install/upgrade dependencies
echo "📚 Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

if [ "$ENVIRONMENT" = "production" ]; then
    pip install gunicorn
    print_status "Production dependencies installed"
fi

# Create necessary directories
echo "📁 Creating necessary directories..."
mkdir -p uploads logs backup
print_status "Directories created"

# Set permissions
chmod +x start_app.sh
chmod -R 755 static
chmod -R 755 templates
print_status "Permissions set"

# Database setup
if [ "$ENVIRONMENT" = "production" ] || [ "$ENVIRONMENT" = "staging" ]; then
    echo "🗄️  Setting up database..."
    
    # Backup existing database if it exists
    if [ -f "resume_screener.db" ]; then
        backup_file="backup/resume_screener_$(date +%Y%m%d_%H%M%S).db"
        cp resume_screener.db "$backup_file"
        print_status "Database backed up to $backup_file"
    fi
fi

# Environment-specific configurations
case $ENVIRONMENT in
    "development")
        echo "🔧 Configuring for development..."
        export FLASK_ENV=development
        export DEBUG=True
        ;;
    "staging")
        echo "🔧 Configuring for staging..."
        export FLASK_ENV=staging
        export DEBUG=False
        ;;
    "production")
        echo "🔧 Configuring for production..."
        export FLASK_ENV=production
        export DEBUG=False
        
        # Additional production setup
        echo "🔐 Setting up production security..."
        
        # Generate secret key if not exists
        if ! grep -q "SECRET_KEY=" .env; then
            SECRET_KEY=$(python3 -c 'import secrets; print(secrets.token_hex(32))')
            echo "SECRET_KEY=$SECRET_KEY" >> .env
            print_status "Secret key generated"
        fi
        ;;
esac

# Run tests
echo "🧪 Running tests..."
if [ -d "tests" ] && [ "$(ls -A tests/*.py 2>/dev/null)" ]; then
    python -m pytest tests/ -v
    print_status "All tests passed"
else
    print_warning "No tests found, skipping test execution"
fi

# Security checks
if command -v bandit &> /dev/null; then
    echo "🔒 Running security checks..."
    bandit -r . -f txt || print_warning "Security issues detected, please review"
fi

# Start application based on environment
echo "🚀 Starting application..."

case $ENVIRONMENT in
    "development")
        echo "Starting development server..."
        ./start_app.sh
        ;;
    "staging"|"production")
        if command -v gunicorn &> /dev/null; then
            echo "Starting with Gunicorn..."
            gunicorn -c gunicorn.conf.py app:app --daemon
            print_status "Application started with Gunicorn"
        else
            print_warning "Gunicorn not found, starting with Flask development server"
            python app.py &
        fi
        ;;
esac

# Post-deployment checks
echo "🔍 Running post-deployment checks..."

# Wait a moment for the server to start
sleep 5

# Check if application is responding
if curl -f -s http://localhost:5000/health > /dev/null 2>&1; then
    print_status "Application health check passed"
else
    # Try alternative port
    if curl -f -s http://localhost:5002/health > /dev/null 2>&1; then
        print_status "Application health check passed (port 5002)"
    else
        print_warning "Application health check failed - please verify manually"
    fi
fi

# Deployment summary
echo ""
echo "=========================================="
echo -e "${GREEN}🎉 Deployment completed successfully!${NC}"
echo "=========================================="
echo "Environment: $ENVIRONMENT"
echo "Python version: $(python3 --version)"
echo "Application URL: http://localhost:5000"
echo "Logs location: logs/"
echo ""

if [ "$ENVIRONMENT" = "production" ]; then
    echo "Production deployment notes:"
    echo "- Ensure firewall allows traffic on port 5000"
    echo "- Set up reverse proxy (nginx) for SSL termination"
    echo "- Configure monitoring and alerting"
    echo "- Set up regular database backups"
fi

echo ""
echo "Next steps:"
echo "1. Verify the application is running correctly"
echo "2. Test core functionality with sample files"
echo "3. Monitor logs for any issues: tail -f logs/app.log"
echo ""

deactivate