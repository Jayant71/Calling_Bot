#!/usr/bin/env python3
"""
Setup script for the AI Recruitment Bot with Bolna integration.
This script will help you get everything running quickly.
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

def run_command(command, description):
    """Run a command and handle errors"""
    print(f"🔄 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed: {e.stderr}")
        return False

def check_python_version():
    """Check if Python version is compatible"""
    if sys.version_info < (3, 8):
        print("❌ Python 3.8 or higher is required")
        return False
    print(f"✅ Python {sys.version.split()[0]} detected")
    return True

def create_env_file():
    """Create .env file from template"""
    if not os.path.exists('.env'):
        if os.path.exists('config_template.env'):
            shutil.copy('config_template.env', '.env')
            print("✅ Created .env file from template")
        else:
            print("⚠️  Please create .env file manually using config_template.env as reference")
    else:
        print("✅ .env file already exists")

def setup_database():
    """Initialize the database"""
    return run_command("python init_db.py", "Database initialization")

def install_dependencies():
    """Install Python dependencies"""
    return run_command("pip install -r requirements.txt", "Installing dependencies")

def create_directories():
    """Create necessary directories"""
    directories = ['data', 'logs']
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        print(f"✅ Created directory: {directory}")

def main():
    """Main setup function"""
    print("🚀 Setting up AI Recruitment Bot with Bolna Integration")
    print("=" * 60)
    
    # Check Python version
    if not check_python_version():
        sys.exit(1)
    
    # Create directories
    create_directories()
    
    # Create .env file
    create_env_file()
    
    # Install dependencies
    if not install_dependencies():
        print("❌ Failed to install dependencies")
        sys.exit(1)
    
    # Initialize database
    if not setup_database():
        print("❌ Failed to initialize database")
        sys.exit(1)
    
    print("\n" + "=" * 60)
    print("🎉 Setup completed successfully!")
    print("\n📋 Next steps:")
    print("1. Copy config_template.env to .env and update with your settings")
    print("2. Run: python run.py")
    print("3. Test: curl http://localhost:8000/health")
    print("4. Add sample data: curl -X POST http://localhost:8000/api/v1/batch/add_sample")
    print("\n🌐 Your bot will be available at: http://localhost:8000")
    print("📊 Voice test interface: http://localhost:8000/voice_test.html")

if __name__ == "__main__":
    main()
