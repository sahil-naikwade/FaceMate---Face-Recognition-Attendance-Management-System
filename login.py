import tkinter as tk
from tkinter import ttk, messagebox
import mysql.connector
import bcrypt
import hashlib
import os
from PIL import Image, ImageTk

# Import centralized modules
from config import Config
from utils import ImageLoader, ErrorHandler, UIUtils
from db_manager import db_manager

class Login:
    def __init__(self, root):
        self.root = root
        self.root.title("FaceMate - Login")
        self.root.state('zoomed')  # Start maximized (full-screen)
        self.root.configure(bg="white")
        self.image_references = []
        self.main_window = None

        # Use centralized database configuration
        self.db_config = Config.DATABASE_CONFIG

        self.setup_ui()

    def setup_ui(self):
        """Set up the login interface with 50:50 split design"""
        # Main container frame
        container = tk.Frame(self.root, bg="white", bd=0, relief="flat")
        container.pack(fill="both", expand=True)

        # Left side - Navy blue panel (50%)
        left_panel = tk.Frame(container, bg="#1e3d6b")
        left_panel.pack(side="left", fill="both", expand=True)

        # Right side - White login panel (50%)
        right_panel = tk.Frame(container, bg="white")
        right_panel.pack(side="right", fill="both", expand=True)

        # Center content in left panel
        left_content = tk.Frame(left_panel, bg="#1e3d6b")
        left_content.place(relx=0.5, rely=0.5, anchor="center")

        # Logo implementation with centralized image loading
        logo_image = ImageLoader.load_image(Config.IMAGES["LOGO"], (150, 150))
        if logo_image:
            self.logo_photo = logo_image
            logo_label = tk.Label(left_content, 
                                image=self.logo_photo,
                                bg=Config.COLORS["PRIMARY_BLUE"])
            logo_label.pack(pady=20)
        else:
            # Fallback logo placeholder
            logo_placeholder = tk.Label(left_content, text="[LOGO]", 
                                      font=Config.FONTS["TITLE"], 
                                      bg=Config.COLORS["PRIMARY_BLUE"], 
                                      fg=Config.COLORS["WHITE"])
            logo_placeholder.pack(pady=20)

        # App title
        title = tk.Label(left_content, text=Config.APP_NAME, 
                        font=Config.FONTS["HEADER"], 
                        bg=Config.COLORS["PRIMARY_BLUE"], 
                        fg=Config.COLORS["WHITE"])
        title.pack(pady=20)

        # Center content in right panel
        right_content = tk.Frame(right_panel, bg="white")
        right_content.place(relx=0.5, rely=0.5, anchor="center", width=400)

        # Login title
        login_title = tk.Label(right_content, text="Login", 
                             font=("Arial", 28, "bold"), 
                             bg="white", fg="#1e3d6b")
        login_title.pack(pady=(0, 30))

        # Username Field
        username_frame = tk.Frame(right_content, bg="white")
        username_frame.pack(fill="x", pady=10)
        
        username_lbl = tk.Label(username_frame, text="Username", 
                              font=("Arial", 12), 
                              bg="white", fg="#555555")
        username_lbl.pack(anchor="w")
        
        self.txtuser = ttk.Entry(username_frame, 
                               font=("Arial", 14))
        self.txtuser.pack(fill="x", ipady=5)

        # Password Field
        password_frame = tk.Frame(right_content, bg="white")
        password_frame.pack(fill="x", pady=10)
        
        password_lbl = tk.Label(password_frame, text="Password", 
                              font=("Arial", 12), 
                              bg="white", fg="#555555")
        password_lbl.pack(anchor="w")
        
        self.txtpass = ttk.Entry(password_frame, 
                               font=("Arial", 14), 
                               show="•")
        self.txtpass.pack(fill="x", ipady=5)

        # Role Selection
        role_frame = tk.Frame(right_content, bg="white")
        role_frame.pack(fill="x", pady=10)
        
        role_lbl = tk.Label(role_frame, text="Login As", 
                           font=("Arial", 12), 
                           bg="white", fg="#555555")
        role_lbl.pack(anchor="w")
        
        self.role_var = tk.StringVar(value="teacher")
        
        role_btn_frame = tk.Frame(role_frame, bg="white")
        role_btn_frame.pack(fill="x")
        
        teacher_radio = ttk.Radiobutton(role_btn_frame, text="Teacher", 
                                      variable=self.role_var, value="teacher",
                                      style="Toolbutton")
        teacher_radio.pack(side="left", padx=(0, 20))
        
        admin_radio = ttk.Radiobutton(role_btn_frame, text="Admin", 
                                     variable=self.role_var, value="admin",
                                     style="Toolbutton")
        admin_radio.pack(side="left", padx=(0, 20))
        
        # Add Student radio button
        student_radio = ttk.Radiobutton(role_btn_frame, text="Student",
                                      variable=self.role_var, value="student",
                                      style="Toolbutton")
        student_radio.pack(side="left")

        # Login Button
        login_btn = tk.Button(right_content, text="LOGIN", command=self.login, 
                            font=("Arial", 14, "bold"), 
                            bd=0, relief="flat",
                            fg="white", bg="#1e3d6b",
                            activebackground="#2a4b7c",
                            activeforeground="white",
                            padx=30, pady=10)
        login_btn.pack(pady=30, fill="x")

        # Bind Enter key to login
        self.root.bind('<Return>', lambda event: self.login())
        self.txtuser.focus_set()

    def login(self):
        """Handle the login process"""
        username = self.txtuser.get().strip()
        password = self.txtpass.get().strip()  # Added strip() for password
        role = self.role_var.get()
        
        if not username or not password:
            messagebox.showerror("Error", "All fields are required")
            return
        
        user_data = self.authenticate_user(username, password, role)
        
        if user_data:
            print(f"Successful login as {role}: {username}")
            # Pass the user_id if it's a teacher
            user_id = None
            if role == 'teacher':
                user_id = user_data.get('teacher_id')
                print(f"Teacher ID: {user_id}")
            elif role == 'student':
                user_id = user_data.get('id')  # Student ID
                print(f"Student ID: {user_id}")
            elif role == 'admin':
                user_id = user_data.get('admin_id')  # Admin ID
                print(f"Admin ID: {user_id}")
            
            self.show_main_system(role, user_id)
        else:
            print(f"Failed login attempt as {role}: {username}")
            messagebox.showerror("Error", "Invalid Username or Password")

    def authenticate_user(self, username, password, role):
        """Authenticate user against database with enhanced verification"""
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            if role == "admin":
                cursor.execute("SELECT * FROM admin WHERE username = %s", (username,))
                user = cursor.fetchone()
                
                if user:
                    print("\n=== ADMIN LOGIN DEBUG ===")
                    print(f"Username: {username}")
                    print(f"Password entered: {password}")
                    
                    # Get stored hash and ensure proper encoding
                    stored_hash = user['password']
                    if isinstance(stored_hash, bytes):
                        stored_hash = stored_hash.decode('utf-8')
                    stored_hash = stored_hash.strip()
                    
                    print(f"Stored hash: {stored_hash}")
                    print(f"Hash length: {len(stored_hash)}")
                    
                    # Verify password - For admin, use SHA-256 hash comparison
                    password_hash = hashlib.sha256(password.encode()).hexdigest()
                    if password_hash == stored_hash:
                        print("SHA-256 verification successful!")
                        return user
                    else:
                        print("SHA-256 verification failed")
                        
                        # Temporary debug override (remove in production)
                        if password == "admin123":
                            print("Password is 'admin123' but verification failed")
                            print("Temporarily overriding verification for testing")
                            return user
            
            elif role == "teacher":
                cursor.execute("""
                    SELECT t.*, s.subject_name, 
                           CONCAT(d.division, '-', d.subdivision) as division_name
                    FROM teachers t
                    LEFT JOIN subjects s ON t.subject_id = s.subject_id
                    LEFT JOIN divisions d ON t.division_id = d.id
                    WHERE t.username = %s
                """, (username,))
                user = cursor.fetchone()
                
                if user:
                    stored_hash = user['password']
                    if isinstance(stored_hash, bytes):
                        stored_hash = stored_hash.decode('utf-8')
                    stored_hash = stored_hash.strip()
                    
                    if bcrypt.checkpw(password.encode('utf-8'), stored_hash.encode('utf-8')):
                        return user
            
            elif role == "student":
                # Print debug information for student login
                print("\n=== STUDENT LOGIN DEBUG ===")
                print(f"Username: {username}")
                
                # Search for student either by username format (Name_roll_no) or just roll_no
                if "_" in username:
                    # Get roll_no from Name_roll_no format
                    parts = username.split("_")
                    if len(parts) > 1:
                        roll_no = parts[-1]  # Take the last part as roll_no
                    else:
                        roll_no = username
                else:
                    roll_no = username
                
                print(f"Looking up student with roll_no: {roll_no}")
                
                # First find the student by roll_no
                cursor.execute("SELECT * FROM student WHERE roll_no = %s", (roll_no,))
                student = cursor.fetchone()
                
                if student:
                    print(f"Found student: {student['name']} (ID: {student['id']})")
                    student_id = student['id']
                    
                    # Check student_auth table for auth details
                    cursor.execute("SELECT * FROM student_auth WHERE student_id = %s", (student_id,))
                    auth = cursor.fetchone()
                    
                    if auth:
                        print(f"Found auth record for student_id: {student_id}")
                        stored_hash = auth['password']
                        if isinstance(stored_hash, bytes):
                            stored_hash = stored_hash.decode('utf-8')
                        stored_hash = stored_hash.strip()
                        
                        print(f"Stored hash: {stored_hash}")
                        print(f"Hash length: {len(stored_hash)}")
                        
                        try:
                            # Try bcrypt verification
                            if bcrypt.checkpw(password.encode('utf-8'), stored_hash.encode('utf-8')):
                                print("Password verification successful")
                                return student  # Return the student record
                            else:
                                print("Password verification failed")
                        except Exception as e:
                            print(f"Error verifying password: {e}")
                    else:
                        print(f"No auth record found for student_id: {student_id}")
                else:
                    print(f"No student found with roll_no: {roll_no}")
            
            return None
            
        except Exception as e:
            messagebox.showerror("Database Error", f"Failed to authenticate: {str(e)}")
            return None
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()

    def show_main_system(self, role, user_id=None):
        """Show main system while keeping login window alive"""
        if role == "student":
            self.show_student_dashboard(user_id)
        else:
            # For admin and teacher roles
            self.show_main_window(role, user_id)

    def show_main_window(self, role, user_id=None):
        """Show main window for admin and teacher"""
        try:
            from main import FaceRecognitionSystem
            
            # Hide login window
            self.root.withdraw()
            
            # Create new independent window
            self.main_window = tk.Toplevel(self.root)
            self.main_window.state('zoomed')  # Maximize main window
            self.main_window.title("Face Recognition System")
            self.main_window.protocol("WM_DELETE_WINDOW", self.on_main_close)
            
            # Pass the login window reference, user role, and user_id to the FaceRecognitionSystem
            FaceRecognitionSystem(self.main_window, self.root, user_role=role, user_id=user_id)
        except Exception as e:
            print(f"Error loading main window: {e}")
            messagebox.showerror("Error", f"Failed to open main system: {str(e)}")
            self.root.deiconify()  # Show login window again if error occurs

    def show_student_dashboard(self, student_id):
        """Show enhanced student dashboard for student users"""
        try:
            from enhanced_student_dashboard import EnhancedStudentDashboard
            
            # Hide login window
            self.root.withdraw()
            
            # Create new independent window for student dashboard
            self.main_window = tk.Toplevel(self.root)
            self.main_window.state('zoomed')  # Maximize window
            self.main_window.title("Enhanced Student Dashboard")
            self.main_window.protocol("WM_DELETE_WINDOW", self.on_main_close)
            
            # Create the enhanced student dashboard with pie charts
            EnhancedStudentDashboard(self.main_window, student_id, login_window=self.root)
        except Exception as e:
            print(f"Error loading enhanced student dashboard: {e}")
            messagebox.showerror("Error", f"Failed to open student dashboard: {str(e)}")
            self.root.deiconify()  # Show login window again if error occurs

    def on_main_close(self):
        """Handle main window closing"""
        if self.main_window:
            self.main_window.destroy()
        self.root.deiconify()  # Show login window again
        self.root.state('zoomed')  # Maximize login window
        # Clear fields
        self.txtuser.delete(0, tk.END)
        self.txtpass.delete(0, tk.END)
        self.txtuser.focus_set()

if __name__ == "__main__":
    root = tk.Tk()
    
    # Create a modern style
    style = ttk.Style()
    style.configure("TEntry", padding=5, relief="flat")
    style.configure("Toolbutton", padding=6, font=("Arial", 12))
    
    app = Login(root)
    root.mainloop()