#!/bin/bash

# AI Resume Screener Application Startup Script
# Handles port conflicts and starts the Flask application consistently

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Change to script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

print_status "Starting AI Resume Screener Application..."

# Load .env file if it exists
if [ -f ".env" ]; then
    print_status "Loading environment variables from .env file..."
    # Export variables from .env, handling comments and empty lines
    set -a  # Automatically export all variables
    source .env
    set +a  # Stop auto-exporting
else
    print_warning ".env file not found, using defaults"
fi

# Get port from environment or use default
APP_PORT=${PORT:-5002}
print_status "Using port: $APP_PORT"

# Function to check if port is in use
check_port() {
    lsof -Pi :$1 -sTCP:LISTEN -t >/dev/null 2>&1
}

# Function to kill processes on port
kill_port() {
    local port=$1
    print_status "Killing processes on port $port..."
    
    if check_port $port; then
        # Get PIDs and kill them
        PIDS=$(lsof -ti:$port)
        if [ ! -z "$PIDS" ]; then
            echo "$PIDS" | xargs kill -9 2>/dev/null || true
            sleep 2  # Wait for processes to die
        fi
        
        # Verify port is free
        if check_port $port; then
            print_error "Failed to free port $port. Please manually kill processes and try again."
            exit 1
        else
            print_success "Port $port is now free"
        fi
    else
        print_status "Port $port is already free"
    fi
}

# Function to verify dependencies
check_dependencies() {
    print_status "Checking Python dependencies..."
    
    # Check if required packages are installed
    python -c "import flask, openai, pdfplumber, docx" 2>/dev/null || {
        print_warning "Some dependencies are missing. Installing..."
        pip install flask openai==1.30.0 httpx==0.25.2 python-docx pdfplumber python-dotenv
    }
    
    print_success "Dependencies verified"
}

# Function to verify OpenAI API key
check_openai_key() {
    if [ -z "$OPENAI_API_KEY" ]; then
        print_error "OPENAI_API_KEY not set in environment variables!"
        print_error "Please add your OpenAI API key to the .env file"
        exit 1
    fi
    print_success "OpenAI API key configured"
}

# Function to create uploads directory
create_directories() {
    local upload_dir=${UPLOAD_FOLDER:-uploads}
    if [ ! -d "$upload_dir" ]; then
        mkdir -p "$upload_dir"
        print_success "Created upload directory: $upload_dir"
    fi
}

# Function to start the application
start_app() {
    print_status "Starting Flask application on port $APP_PORT..."
    print_status "Application will be available at: http://localhost:$APP_PORT"
    print_status "Press Ctrl+C to stop the server"
    echo ""
    
    # Start the application
    python app.py
}

# Function for cleanup on exit
cleanup() {
    print_status "Shutting down application..."
    exit 0
}

# Set up signal handling
trap cleanup SIGINT SIGTERM

# Main execution flow
main() {
    print_status "AI Resume Screener - Startup Script"
    print_status "=================================="
    
    # Step 1: Kill any existing processes on the port
    kill_port $APP_PORT
    
    # Step 2: Check dependencies
    check_dependencies
    
    # Step 3: Verify OpenAI API key
    check_openai_key
    
    # Step 4: Create necessary directories
    create_directories
    
    # Step 5: Start the application
    start_app
}

# Run main function
main "$@"