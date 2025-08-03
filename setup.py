#!/usr/bin/env python3
"""
Setup script for FaceMate application.
This script helps users configure the application and set up the environment.
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

def print_banner():
    """Print application banner."""
    print("=" * 60)
    print("           FaceMate Setup Script")
    print("=" * 60)
    print()

def check_python_version():
    """Check if Python version is compatible."""
    if sys.version_info < (3, 8):
        print("❌ Error: Python 3.8 or higher is required.")
        print(f"Current version: {sys.version}")
        return False
    print(f"✅ Python version: {sys.version.split()[0]}")
    return True

def create_virtual_environment():
    """Create virtual environment if it doesn't exist."""
    venv_path = Path("venv")
    if venv_path.exists():
        print("✅ Virtual environment already exists")
        return True
    
    print("📦 Creating virtual environment...")
    try:
        subprocess.run([sys.executable, "-m", "venv", "venv"], check=True)
        print("✅ Virtual environment created successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to create virtual environment: {e}")
        return False

def install_requirements():
    """Install required packages."""
    print("📦 Installing requirements...")
    try:
        # Determine the correct pip path
        if os.name == 'nt':  # Windows
            pip_path = "venv\\Scripts\\pip"
        else:  # Unix/Linux/macOS
            pip_path = "venv/bin/pip"
        
        subprocess.run([pip_path, "install", "-r", "requirements.txt"], check=True)
        print("✅ Requirements installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install requirements: {e}")
        return False

def setup_environment_file():
    """Set up the environment file."""
    env_file = Path(".env")
    env_example = Path("env.example")
    
    if env_file.exists():
        print("✅ Environment file already exists")
        return True
    
    if not env_example.exists():
        print("❌ env.example file not found")
        return False
    
    print("📝 Creating environment file...")
    try:
        shutil.copy(env_example, env_file)
        print("✅ Environment file created from template")
        print("⚠️  Please edit .env file with your database credentials")
        return True
    except Exception as e:
        print(f"❌ Failed to create environment file: {e}")
        return False

def create_directories():
    """Create necessary directories."""
    directories = [
        "data",
        "AttendanceFiles", 
        "attendance_records",
        "student_portal_files",
        "images",
        "logs"
    ]
    
    print("📁 Creating directories...")
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
        print(f"✅ Created directory: {directory}")
    
    return True

def check_database_connection():
    """Check database connection."""
    print("🔍 Checking database connection...")
    
    # Try to import config and test connection
    try:
        sys.path.append(str(Path.cwd()))
        from config import Config
        from db_manager import db_manager
        
        if db_manager.test_connection():
            print("✅ Database connection successful")
            return True
        else:
            print("❌ Database connection failed")
            print("⚠️  Please check your database configuration in .env file")
            return False
    except Exception as e:
        print(f"❌ Database check failed: {e}")
        print("⚠️  Please ensure MySQL is running and .env is configured")
        return False

def print_next_steps():
    """Print next steps for the user."""
    print("\n" + "=" * 60)
    print("🎉 Setup completed!")
    print("=" * 60)
    print("\nNext steps:")
    print("1. Edit .env file with your database credentials")
    print("2. Set up your MySQL database:")
    print("   - Create database: CREATE DATABASE face_recognizer;")
    print("   - Import schema: mysql -u root -p face_recognizer < face_recognizer.sql")
    print("3. Activate virtual environment:")
    if os.name == 'nt':  # Windows
        print("   venv\\Scripts\\activate")
    else:  # Unix/Linux/macOS
        print("   source venv/bin/activate")
    print("4. Run the application:")
    print("   python main.py")
    print("\nFor more information, see README.md")

def main():
    """Main setup function."""
    print_banner()
    
    # Check Python version
    if not check_python_version():
        sys.exit(1)
    
    # Create virtual environment
    if not create_virtual_environment():
        sys.exit(1)
    
    # Install requirements
    if not install_requirements():
        sys.exit(1)
    
    # Setup environment file
    if not setup_environment_file():
        sys.exit(1)
    
    # Create directories
    if not create_directories():
        sys.exit(1)
    
    # Check database connection (optional)
    check_database_connection()
    
    # Print next steps
    print_next_steps()

if __name__ == "__main__":
    main() 