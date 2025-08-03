"""
Utility module for FaceMate application.
This module provides common utility functions and improved error handling.
"""

import os
import logging
import traceback
from typing import Optional, Any, Callable
from tkinter import messagebox
from PIL import Image, ImageTk
from config import Config
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('facemate.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class ImageLoader:
    """Utility class for loading and handling images."""
    
    @staticmethod
    def load_image(image_name: str, size: tuple = None, fallback_text: str = None) -> Optional[ImageTk.PhotoImage]:
        """
        Load an image with error handling and optional resizing.
        
        Args:
            image_name: Name of the image file or full path
            size: Tuple (width, height) for resizing
            fallback_text: Text to display if image loading fails
            
        Returns:
            ImageTk.PhotoImage object or None if loading fails
        """
        try:
            # Check if it's a full path or just filename
            if os.path.isabs(image_name):
                image_path = Path(image_name)
            else:
                image_path = Config.get_image_path(image_name)
            
            if not image_path.exists():
                logger.warning(f"Image not found: {image_path}")
                return None
            
            # Load and optionally resize image
            img = Image.open(image_path)
            if size:
                img = img.resize(size, Image.LANCZOS)
            
            return ImageTk.PhotoImage(img)
            
        except Exception as e:
            logger.error(f"Error loading image {image_name}: {e}")
            return None
    
    @staticmethod
    def load_background_image(image_name: str, window_size: tuple = (1530, 790)) -> Optional[ImageTk.PhotoImage]:
        """Load a background image with default window sizing."""
        return ImageLoader.load_image(image_name, window_size)


class ErrorHandler:
    """Centralized error handling utility."""
    
    @staticmethod
    def handle_error(error: Exception, title: str = "Error", 
                    show_user: bool = True, log_traceback: bool = True) -> None:
        """
        Handle errors with consistent logging and user notification.
        
        Args:
            error: The exception that occurred
            title: Title for the error dialog
            show_user: Whether to show error dialog to user
            log_traceback: Whether to log the full traceback
        """
        error_msg = str(error)
        logger.error(f"{title}: {error_msg}")
        
        if log_traceback:
            logger.error(f"Traceback: {traceback.format_exc()}")
        
        if show_user:
            messagebox.showerror(title, f"An error occurred:\n{error_msg}")
    
    @staticmethod
    def safe_execute(func: Callable, *args, error_title: str = "Operation Failed", 
                    show_error: bool = True, default_return: Any = None, **kwargs) -> Any:
        """
        Safely execute a function with error handling.
        
        Args:
            func: Function to execute
            *args: Function arguments
            error_title: Title for error dialog
            show_error: Whether to show error to user
            default_return: Value to return on error
            **kwargs: Function keyword arguments
            
        Returns:
            Function result or default_return on error
        """
        try:
            return func(*args, **kwargs)
        except Exception as e:
            ErrorHandler.handle_error(e, error_title, show_error)
            return default_return


class ValidationUtils:
    """Input validation utilities."""
    
    @staticmethod
    def validate_required_fields(fields: dict) -> tuple[bool, list]:
        """
        Validate that required fields are not empty.
        
        Args:
            fields: Dictionary of field_name: field_value
            
        Returns:
            Tuple of (is_valid, list_of_empty_fields)
        """
        empty_fields = []
        for field_name, field_value in fields.items():
            if not field_value or str(field_value).strip() == "":
                empty_fields.append(field_name)
        
        return len(empty_fields) == 0, empty_fields
    
    @staticmethod
    def validate_roll_number(roll_no: str) -> bool:
        """Validate roll number format."""
        if not roll_no:
            return False
        # Add your roll number validation logic here
        return len(roll_no.strip()) > 0
    
    @staticmethod
    def validate_email(email: str) -> bool:
        """Basic email validation."""
        import re
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None if email else False


class FileUtils:
    """File operation utilities."""
    
    @staticmethod
    def ensure_directory_exists(directory_path: str) -> bool:
        """
        Ensure a directory exists, create if it doesn't.
        
        Args:
            directory_path: Path to the directory
            
        Returns:
            True if directory exists or was created successfully
        """
        try:
            Path(directory_path).mkdir(parents=True, exist_ok=True)
            return True
        except Exception as e:
            logger.error(f"Failed to create directory {directory_path}: {e}")
            return False
    
    @staticmethod
    def safe_file_operation(operation: Callable, filename: str, 
                          error_title: str = "File Operation Error") -> Any:
        """
        Safely perform file operations with error handling.
        
        Args:
            operation: File operation function
            filename: Name of the file
            error_title: Title for error dialog
            
        Returns:
            Operation result or None on error
        """
        try:
            return operation(filename)
        except FileNotFoundError:
            error_msg = f"File not found: {filename}"
            logger.error(error_msg)
            messagebox.showerror(error_title, error_msg)
            return None
        except PermissionError:
            error_msg = f"Permission denied accessing file: {filename}"
            logger.error(error_msg)
            messagebox.showerror(error_title, error_msg)
            return None
        except Exception as e:
            ErrorHandler.handle_error(e, error_title)
            return None


class UIUtils:
    """UI-related utility functions."""
    
    @staticmethod
    def center_window(window, width: int = 800, height: int = 600) -> None:
        """Center a window on the screen."""
        try:
            # Get screen dimensions
            screen_width = window.winfo_screenwidth()
            screen_height = window.winfo_screenheight()
            
            # Calculate position
            x = (screen_width - width) // 2
            y = (screen_height - height) // 2
            
            # Set window geometry
            window.geometry(f"{width}x{height}+{x}+{y}")
        except Exception as e:
            logger.error(f"Error centering window: {e}")
    
    @staticmethod
    def configure_treeview_columns(treeview, columns: dict) -> None:
        """
        Configure treeview columns with specified widths and headings.
        
        Args:
            treeview: Tkinter Treeview widget
            columns: Dictionary of column_name: width
        """
        try:
            for col_name, width in columns.items():
                treeview.heading(col_name, text=col_name.replace('_', ' ').title())
                treeview.column(col_name, width=width)
        except Exception as e:
            logger.error(f"Error configuring treeview columns: {e}")
    
    @staticmethod
    def show_info_message(title: str, message: str, parent=None) -> None:
        """Show an information message box."""
        messagebox.showinfo(title, message, parent=parent)
    
    @staticmethod
    def show_warning_message(title: str, message: str, parent=None) -> None:
        """Show a warning message box."""
        messagebox.showwarning(title, message, parent=parent)
    
    @staticmethod
    def show_error_message(title: str, message: str, parent=None) -> None:
        """Show an error message box."""
        messagebox.showerror(title, message, parent=parent)
    
    @staticmethod
    def ask_yes_no(title: str, message: str, parent=None) -> bool:
        """Ask a yes/no question."""
        return messagebox.askyesno(title, message, parent=parent)


class DataUtils:
    """Data processing utilities."""
    
    @staticmethod
    def format_datetime(dt, format_string: str = "%Y-%m-%d %H:%M:%S") -> str:
        """Format datetime object to string."""
        try:
            return dt.strftime(format_string) if dt else ""
        except Exception as e:
            logger.error(f"Error formatting datetime: {e}")
            return str(dt) if dt else ""
    
    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """Sanitize filename by removing invalid characters."""
        import re
        # Remove invalid characters for Windows/Unix
        sanitized = re.sub(r'[<>:"/\\|?*]', '_', filename)
        return sanitized.strip()
    
    @staticmethod
    def export_to_csv(data: list, filename: str, headers: list = None) -> bool:
        """
        Export data to CSV file.
        
        Args:
            data: List of data rows
            filename: Output filename
            headers: Optional list of column headers
            
        Returns:
            True if export successful
        """
        try:
            import csv
            with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile)
                if headers:
                    writer.writerow(headers)
                writer.writerows(data)
            logger.info(f"Data exported to {filename}")
            return True
        except Exception as e:
            logger.error(f"Error exporting to CSV: {e}")
            return False


# Decorator for error handling
def handle_exceptions(title: str = "Error", show_user: bool = True):
    """Decorator for automatic exception handling."""
    def decorator(func):
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                ErrorHandler.handle_error(e, title, show_user)
                return None
        return wrapper
    return decorator


# Initialize logging for the application
def setup_application_logging():
    """Set up application-wide logging configuration."""
    log_file = Config.BASE_DIR / "logs" / "facemate.log"
    log_file.parent.mkdir(exist_ok=True)
    
    # Configure file handler
    file_handler = logging.FileHandler(log_file)
    file_handler.setLevel(logging.INFO)
    
    # Configure console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.WARNING)
    
    # Set format
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)


# Initialize logging when module is imported
setup_application_logging()
