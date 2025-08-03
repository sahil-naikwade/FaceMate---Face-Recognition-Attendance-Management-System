"""
Configuration module for FaceMate application.
This module centralizes all configuration settings and constants.
"""

import os
from pathlib import Path
from typing import Dict, Any
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Config:
    """Configuration class that manages all application settings."""
    
    # Application settings
    APP_NAME = "FaceMate"
    APP_VERSION = "1.0.0"
    
    # Get base directory
    BASE_DIR = Path(__file__).resolve().parent
    
    # Database configuration - using environment variables
    DATABASE_CONFIG = {
        "host": os.getenv("DB_HOST", "localhost"),
        "user": os.getenv("DB_USER", "root"),
        "password": os.getenv("DB_PASSWORD", ""),  # Must be set in environment
        "database": os.getenv("DB_NAME", "face_recognizer"),
        "charset": "utf8mb4",
        "autocommit": True
    }
    
    # Security configuration
    SECRET_KEY = os.getenv("SECRET_KEY", "default-secret-key-change-in-production")
    ENCRYPTION_KEY = os.getenv("ENCRYPTION_KEY", "default-encryption-key-change-in-production")
    
    # Application environment
    APP_ENV = os.getenv("APP_ENV", "development")
    DEBUG = os.getenv("DEBUG", "True").lower() == "true"
    
    # Logging configuration
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    LOG_FILE = os.getenv("LOG_FILE", "facemate.log")
    
    # Directory paths
    IMAGES_DIR = BASE_DIR / "images"
    DATA_DIR = BASE_DIR / "data"
    ATTENDANCE_FILES_DIR = BASE_DIR / "AttendanceFiles"
    ATTENDANCE_RECORDS_DIR = BASE_DIR / "attendance_records"
    STUDENT_PORTAL_FILES_DIR = BASE_DIR / "student_portal_files"
    
    # File paths
    FACE_ENCODINGS_FILE = BASE_DIR / "face_encodings.pkl"
    
    # UI Settings
    WINDOW_GEOMETRY = "1530x790+0+0"
    
    # Theme colors
    COLORS = {
        "NAVY_BLUE": "#001f3f",
        "WHITE": "#ffffff",
        "ACCENT_BLUE": "#0074D9",
        "PRIMARY_BLUE": "#1e3d6b",
        "LIGHT_GRAY": "#f8f9fa",
        "DARK_GRAY": "#6c757d",
        "SUCCESS_GREEN": "#28a745",
        "WARNING_ORANGE": "#ffc107",
        "DANGER_RED": "#dc3545",
        "INFO_BLUE": "#17a2b8"
    }
    
    # Font settings
    FONTS = {
        "HEADER": ("Helvetica", 35, "bold"),
        "BUTTON": ("Helvetica", 16, "bold"),
        "TITLE": ("Arial", 28, "bold"),
        "SUBTITLE": ("Arial", 16, "bold"),
        "BODY": ("Arial", 12),
        "BODY_BOLD": ("Arial", 12, "bold"),
        "SMALL": ("Arial", 10)
    }
    
    # Image file names
    IMAGES = {
        "BACKGROUND": "bg.jpg",
        "BACKGROUND_2": "bg2.jpg",
        "LOGO": "logo.png",
        "STUDENT_DETAILS": "sd1.jpg",
        "FACE_DETECTOR": "traindata1.png",
        "ATTENDANCE": "at1.png",
        "TRAIN_DATA": "attendance.jpg",
        "PHOTOS": "photo1.jpg",
        "ATTENDANCE_RECORDS": "attendance.jpg",
        "STUDENT_PORTAL": "Student Portal.png",
        "TEACHER_ICON": "teacher_icon.png",
        "HELP_ICON": "help_icon.png",
        "ATTENDANCE_2": "Attendance2.jpeg"
    }
    
    # Face recognition settings
    FACE_RECOGNITION = {
        "USE_FACENET": os.getenv("USE_FACENET", "True").lower() == "true",
        "FACE_ENCODINGS_THRESHOLD": float(os.getenv("FACE_ENCODINGS_THRESHOLD", "0.6")),
        "IMAGE_SIZE": (160, 160),
        "TRAINING_IMAGES_COUNT": 100
    }
    
    # Default values for dropdowns
    COURSES = [
        "Select Course",
        "Computer Science",
        "Mechanical Engineering", 
        "Electronics Engineering",
        "Civil Engineering",
        "Information Technology"
    ]
    
    YEARS = ["Select Year", "1", "2", "3", "4"]
    
    ATTENDANCE_STATUS = ["Status", "Present", "Absent"]
    
    @classmethod
    def validate_config(cls):
        """Validate that required environment variables are set."""
        required_vars = ["DB_PASSWORD"]
        missing_vars = []
        
        for var in required_vars:
            if not os.getenv(var):
                missing_vars.append(var)
        
        if missing_vars:
            raise ConfigError(f"Missing required environment variables: {', '.join(missing_vars)}")
    
    @classmethod
    def ensure_directories(cls):
        """Create necessary directories if they don't exist."""
        directories = [
            cls.IMAGES_DIR,
            cls.DATA_DIR,
            cls.ATTENDANCE_FILES_DIR,
            cls.ATTENDANCE_RECORDS_DIR,
            cls.STUDENT_PORTAL_FILES_DIR
        ]
        
        for directory in directories:
            directory.mkdir(exist_ok=True)
    
    @classmethod
    def get_image_path(cls, image_name: str) -> Path:
        """Get full path for an image file."""
        return cls.IMAGES_DIR / image_name
    
    @classmethod
    def get_data_path(cls, filename: str) -> Path:
        """Get full path for a data file."""
        return cls.DATA_DIR / filename


class DatabaseError(Exception):
    """Custom exception for database-related errors."""
    pass


class ConfigError(Exception):
    """Custom exception for configuration-related errors."""
    pass


# Validate configuration on import
try:
    Config.validate_config()
except ConfigError as e:
    print(f"Configuration Error: {e}")
    print("Please set up your environment variables. See env.example for reference.")

# Create directories on import
Config.ensure_directories()
