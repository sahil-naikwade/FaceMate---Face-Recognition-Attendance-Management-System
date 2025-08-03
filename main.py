from tkinter import *
from tkinter import ttk, messagebox
from PIL import Image, ImageTk
import sv_ttk
import os
import sys
from time import strftime
from datetime import datetime

# Add project directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Import centralized modules
from config import Config
from utils import ImageLoader, ErrorHandler, UIUtils, handle_exceptions
from db_manager import db_manager

# Import application modules
from train import Train
from face_recognition_module import FaceRecognition
from attendance import Attendance
from AttendanceRecords import AttendanceRecords
from TeachersAccountManager import TeacherAccountManager
from HelpDesk import HelpDesk
from student_portal import StudentPortal

class FaceRecognitionSystem:
    def __init__(self, root, login_window=None, user_role="teacher", user_id=None):
        self.root = root
        self.login_window = login_window
        self.user_role = user_role
        self.user_id = user_id
        
        print(f"Initializing main system with role={user_role}, id={user_id}")
        
        # Configure window
        self.root.geometry(Config.WINDOW_GEOMETRY)
        self.root.title(f"{Config.APP_NAME} - {user_role.capitalize()}")
        
        # Apply theme and setup UI
        sv_ttk.set_theme("light")
        
        # Initialize UI with error handling
        if not self.setup_ui():
            ErrorHandler.handle_error(
                Exception("Failed to initialize user interface"),
                "Initialization Error"
            )
            return

        # Handle window close
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def on_close(self):
        """Handle window closing"""
        self.logout()

    @handle_exceptions("UI Setup Error")
    def setup_ui(self):
        """Setup the main interface with improved error handling"""
        try:
            # Background
            self.setup_background()
            
            # Time label
            self.add_time_label()
            
            # Add logout button at top right
            self.add_logout_button()
            
            # Main container
            container = Frame(self.root, bg=Config.COLORS["WHITE"])
            container.place(relx=0.5, rely=0.5, anchor=CENTER)
            
            # Grid configuration (4 columns x 2 rows)
            for i in range(4):
                container.columnconfigure(i, weight=1, pad=20)
            for i in range(2):
                container.rowconfigure(i, weight=1, pad=20)
            
            # Create buttons with labels
            self.create_buttons_with_labels(container)
            
            return True
            
        except Exception as e:
            ErrorHandler.handle_error(e, "UI Setup Error")
            return False

    def add_logout_button(self):
        """Add logout button to top right"""
        logout_frame = Frame(self.root, bg=Config.COLORS["WHITE"])
        logout_frame.place(relx=0.98, y=10, anchor=NE)
        
        logout_btn = ttk.Button(
            logout_frame, 
            text="Logout", 
            command=self.logout,
            style="Accent.TButton",
            width=10
        )
        logout_btn.pack(padx=5, pady=5)

    def logout(self):
        """Handle logout process"""
        if UIUtils.ask_yes_no("Logout", "Are you sure you want to logout?"):
            try:
                if self.login_window:
                    self.login_window.deiconify()  # Show login window
                self.root.destroy()  # Close main window
            except Exception as e:
                ErrorHandler.handle_error(e, "Logout Error")

    def setup_background(self):
        """Setup background image with improved error handling"""
        try:
            # Try to load background image using centralized image loader
            bg_image = ImageLoader.load_background_image(Config.IMAGES["BACKGROUND"])
            
            if bg_image:
                self.bg_image = bg_image
                Label(self.root, image=self.bg_image).place(x=0, y=0)
            else:
                # Fallback to solid color background
                self.create_background_frame()
                
        except Exception as e:
            ErrorHandler.handle_error(e, "Background Setup Error", show_user=False)
            self.create_background_frame()

    def create_background_frame(self):
        """Fallback background using config colors"""
        Frame(
            self.root, 
            bg=Config.COLORS["NAVY_BLUE"]
        ).place(x=0, y=0, width=1530, height=790)

    def add_time_label(self):
        """Add clock and date to interface"""
        def update_time():
            current_time = strftime('%I:%M %p')
            current_date = strftime('%a, %b %d, %Y')
            time_lbl.config(text=f"{current_time}\n{current_date}")
            time_lbl.after(1000, update_time)

        time_lbl = Label(
            self.root, 
            font=Config.FONTS["BODY_BOLD"], 
            bg=Config.COLORS["WHITE"],
            justify=CENTER
        )
        time_lbl.place(x=20, y=0, width=150, height=50)
        update_time()

    def create_buttons_with_labels(self, container):
        """Create buttons based on user role"""
        buttons = [
            ("sd1.jpg", "Student Details", self.student_details, 0, 0),
            ("traindata1.png", "Face Detector", self.face_data, 1, 0),
            ("at1.png", "Attendance", self.attendance_data, 2, 0),
            ("attendance.jpg", "Train Data", self.train_data, 0, 1),
            ("photo1.jpg", "Photos", self.open_img, 1, 1),
            ("attendance.jpg", "Attendance Records", self.attendance_records_data, 2, 1),
            ("Student Portal.png", "Student Portal", self.student_portal, 3, 1)  # Fixed filename case
        ]
        
        if self.user_role == "admin":
            buttons.append(("teacher_icon.png", "Teacher Accounts", self.teacher_accounts, 3, 0))
        
        if self.user_role == "teacher":
            buttons.append(("help_icon.png", "Help Desk", self.help_desk, 3, 0))
        
        for img_name, text, command, col, row in buttons:
            btn_frame = Frame(container, bg=Config.COLORS["WHITE"])
            btn_frame.grid(row=row, column=col, padx=10, pady=10)
            
            # Use centralized image loading
            img_photo = ImageLoader.load_image(img_name, (220, 220))
            
            if img_photo:
                btn_img = ttk.Button(btn_frame, image=img_photo, command=command)
                btn_img.image = img_photo  # Keep reference to prevent garbage collection
                btn_img.pack(pady=(0, 5))
            else:
                # Fallback to text button if image loading fails
                btn_img = ttk.Button(btn_frame, text=text, command=command)
                btn_img.pack(pady=(0, 5))
            
            Label(btn_frame, text=text, font=Config.FONTS["BUTTON"], bg=Config.COLORS["WHITE"]).pack()

    def help_desk(self):
        """Show help desk window - only for teachers"""
        self.open_window(HelpDesk)

    def teacher_accounts(self):
        """Only allow admin access"""
        if self.user_role == "admin":
            self.open_window(TeacherAccountManager)
        else:
            messagebox.showerror("Access Denied", "Admin privileges required")

    def open_img(self):
        """Open photos directory"""
        data_folder = os.path.join(os.path.dirname(__file__), "data")
        if os.path.exists(data_folder):
            os.startfile(data_folder)
        else:
            messagebox.showerror("Error", "Data folder not found")

    def student_details(self):
        try:
            from student import Student
            self.open_window(Student)
        except ImportError:
            messagebox.showinfo("Information", "Student management module not available.")
        except Exception as e:
            print(f"Error importing Student class: {e}")
            messagebox.showerror("Error", f"Failed to open Student Management: {str(e)}")

    def train_data(self):
        self.open_window(Train)

    def face_data(self):
        print(f"Face data called with user_role={self.user_role}, user_id={self.user_id}")
        try:
            new_window = Toplevel(self.root)
            app = FaceRecognition(new_window, user_role=self.user_role, user_id=self.user_id)
            if new_window.winfo_exists():
                try:
                    new_window.grab_set()
                except Exception as e:
                    print(f"Could not make window modal: {e}")
        except Exception as e:
            print(f"Error opening Face Recognition window: {e}")
            messagebox.showerror("Error", f"Failed to open Face Recognition: {str(e)}")

    def attendance_data(self):
        self.open_window(Attendance)

    def attendance_records_data(self):
        try:
            print(f"Opening AttendanceRecords with role={self.user_role}, id={self.user_id}")
            new_window = Toplevel(self.root)
            app = AttendanceRecords(new_window, user_role=self.user_role, user_id=self.user_id)
            if new_window.winfo_exists():
                try:
                    new_window.grab_set()
                except Exception as e:
                    print(f"Could not make window modal: {e}")
            return app
        except Exception as e:
            print(f"Error opening AttendanceRecords window: {e}")
            messagebox.showerror("Error", f"Failed to open AttendanceRecords: {str(e)}")
            return None

    def student_portal(self):
        """Open student portal module - with enhanced error handling"""
        try:
            new_window = Toplevel(self.root)
            app = StudentPortal(
                new_window, 
                user_role=self.user_role, 
                user_id=self.user_id
            )
            
            # Verify required methods exist
            if not hasattr(app, 'on_subject_selected'):
                raise AttributeError("StudentPortal is missing required method 'on_subject_selected'")
                
            if new_window.winfo_exists():
                try:
                    new_window.grab_set()
                except Exception as e:
                    print(f"Could not make window modal: {e}")
            return app
            
        except AttributeError as ae:
            error_msg = f"Student Portal configuration error: {str(ae)}"
            print(error_msg)
            messagebox.showerror("Configuration Error", error_msg)
            if 'new_window' in locals() and new_window.winfo_exists():
                new_window.destroy()
            return None
            
        except Exception as e:
            error_msg = f"Error opening Student Portal: {str(e)}"
            print(error_msg)
            messagebox.showerror("Error", error_msg)
            if 'new_window' in locals() and new_window.winfo_exists():
                new_window.destroy()
            return None

    def open_window(self, window_class):
        try:
            new_window = Toplevel(self.root)
            app = window_class(new_window)
            if new_window.winfo_exists():
                try:
                    new_window.grab_set()
                except Exception as e:
                    print(f"Could not make window modal: {e}")
            return app
        except Exception as e:
            print(f"Error opening window: {e}")
            messagebox.showerror("Error", f"Failed to open window: {str(e)}")
            return None

if __name__ == "__main__":
    root = Tk()
    app = FaceRecognitionSystem(root, user_role="teacher", user_id=1)
    root.mainloop()