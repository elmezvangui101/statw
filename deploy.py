#!/usr/bin/env python3
"""
StatW Deployment Helper Script
Automates environment setup and validation for Railway + Vercel deployment
"""

import os
import secrets
import json
import subprocess
import sys
from pathlib import Path

def generate_secret_key():
    """Generate a secure secret key for production."""
    return secrets.token_urlsafe(32)

def create_env_files():
    """Create environment files with secure defaults."""
    secret_key = generate_secret_key()
    
    # Backend production environment
    backend_env = f"""# Production Environment Configuration for Railway
# Copy these variables to Railway's environment variables section

# Application Settings
APP_NAME=StatW API
APP_VERSION=1.0.0
DEBUG=false
API_V1_PREFIX=/api/v1

# Security (CRITICAL - Generated secure key)
SECRET_KEY={secret_key}
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

# Database (Railway will provide these automatically)
# DATABASE_URL will be set by Railway PostgreSQL service

# Redis (Railway will provide these automatically)
# REDIS_HOST will be set by Railway Redis service
# REDIS_PORT=6379
# REDIS_PASSWORD will be set by Railway Redis service

# Cache TTL Settings (seconds)
CACHE_TTL_PLAYERS=3600
CACHE_TTL_TEAMS=7200
CACHE_TTL_GAMES=1800
CACHE_TTL_STATS=900
CACHE_TTL_FANTASY=600

# Rate Limiting (requests per minute)
RATE_LIMIT_FREE=60
RATE_LIMIT_PREMIUM=300
RATE_LIMIT_ADMIN=1000

# CORS Origins (Update with your frontend domain)
CORS_ORIGINS=["https://your-frontend-domain.vercel.app"]

# Pagination
DEFAULT_PAGE_SIZE=20
MAX_PAGE_SIZE=100

# Logging
LOG_LEVEL=INFO

# Railway specific
PORT=8000
"""

    # Frontend production environment
    frontend_env = """# Frontend Production Environment Variables for Vercel
# Add these to your Vercel project's environment variables

# API Configuration
# Replace with your Railway backend URL after deployment
NEXT_PUBLIC_API_URL=https://your-railway-backend.railway.app

# Environment
NODE_ENV=production
"""

    # Write files
    with open('.env.production', 'w') as f:
        f.write(backend_env)
    
    with open('frontend/.env.production', 'w') as f:
        f.write(frontend_env)
    
    print(f"✅ Generated secure SECRET_KEY: {secret_key}")
    print("✅ Created .env.production files")
    return secret_key

def validate_project_structure():
    """Validate that all required files exist."""
    required_files = [
        'requirements.txt',
        'railway.json',
        'Procfile',
        'backend/app/main.py',
        'frontend/package.json',
        'frontend/vercel.json'
    ]
    
    missing_files = []
    for file_path in required_files:
        if not os.path.exists(file_path):
            missing_files.append(file_path)
    
    if missing_files:
        print("❌ Missing required files:")
        for file in missing_files:
            print(f"   - {file}")
        return False
    
    print("✅ All required deployment files present")
    return True

def check_git_status():
    """Check if git repository is clean and ready for deployment."""
    try:
        # Check if git repo exists
        result = subprocess.run(['git', 'status', '--porcelain'], 
                              capture_output=True, text=True, check=True)
        
        if result.stdout.strip():
            print("⚠️  Uncommitted changes detected:")
            print(result.stdout)
            print("Consider committing changes before deployment")
        else:
            print("✅ Git repository is clean")
        
        # Get current branch
        branch_result = subprocess.run(['git', 'branch', '--show-current'], 
                                     capture_output=True, text=True, check=True)
        current_branch = branch_result.stdout.strip()
        print(f"📍 Current branch: {current_branch}")
        
        return True
    except subprocess.CalledProcessError:
        print("❌ Git repository not found or not initialized")
        return False

def print_deployment_checklist(secret_key):
    """Print deployment checklist."""
    print("\n" + "="*60)
    print("🚀 DEPLOYMENT CHECKLIST")
    print("="*60)
    
    print("\n📋 Pre-deployment:")
    print("   ☐ Push code to GitHub")
    print("   ☐ Create Railway account")
    print("   ☐ Create Vercel account")
    
    print("\n🚂 Railway Setup:")
    print("   ☐ Create new project from GitHub repo")
    print("   ☐ Add PostgreSQL database service")
    print("   ☐ Add Redis database service")
    print("   ☐ Set environment variables (see .env.production)")
    print(f"   ☐ Use SECRET_KEY: {secret_key}")
    print("   ☐ Run database migrations: alembic upgrade head")
    
    print("\n▲ Vercel Setup:")
    print("   ☐ Create new project from GitHub repo")
    print("   ☐ Set root directory to 'frontend'")
    print("   ☐ Set NEXT_PUBLIC_API_URL to Railway backend URL")
    print("   ☐ Deploy and test")
    
    print("\n🔄 Final Steps:")
    print("   ☐ Update CORS_ORIGINS in Railway with Vercel URL")
    print("   ☐ Test backend health: /health endpoint")
    print("   ☐ Test frontend connectivity")
    print("   ☐ Test API documentation: /api/docs")
    
    print("\n📖 For detailed instructions, see DEPLOYMENT_GUIDE.md")
    print("="*60)

def main():
    """Main deployment preparation function."""
    print("🚀 StatW Deployment Helper")
    print("="*40)
    
    # Change to project root
    os.chdir(Path(__file__).parent)
    
    # Validate project structure
    if not validate_project_structure():
        print("\n❌ Project structure validation failed")
        sys.exit(1)
    
    # Check git status
    check_git_status()
    
    # Create environment files
    secret_key = create_env_files()
    
    # Print deployment checklist
    print_deployment_checklist(secret_key)
    
    print("\n✅ Deployment preparation complete!")
    print("📖 Follow the DEPLOYMENT_GUIDE.md for step-by-step instructions")

if __name__ == "__main__":
    main()