#!/usr/bin/env python3
"""
Resume Screener Application Launcher
"""
import os
import sys
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Add the project root to Python path
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

from app import app

if __name__ == '__main__':
    # Get port from environment variable or use default
    port = int(os.getenv('PORT', 5002))
    
    print("🚀 Starting AI Resume Screener")
    print(f"📁 Working directory: {project_root}")
    print(f"🌐 Server will be available at: http://localhost:{port}")
    print("📋 Make sure your .env file contains the OpenAI API key")
    print(f"🔌 Using PORT from .env: {port}")
    print("-" * 50)
    
    app.run(
        host='0.0.0.0',
        port=port,
        debug=True
    )