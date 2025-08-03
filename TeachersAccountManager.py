import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import mysql.connector
import bcrypt
from PIL import Image, ImageTk
import os
import random
import string

class TeacherAccountManager:
    def __init__(self, root):
        self.root = root
        self.root.title("Teacher Account Management")
        self.root.geometry("1000x700")
        
        # Database configuration
        self.db_config = {
            "host": "localhost",
            "user": "root",
            "password": "Sahil@2004",
            "database": "face_recognizer"
        }
        
        # Create junction table if it doesn't exist
        self.create_junction_table()
        
        # Load and set background image
        self.setup_background()
        
        # Setup UI components
        self.setup_ui()
        self.load_teachers()
    
    def create_junction_table(self):
        """Create the teacher_subjects junction table if it doesn't exist"""
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor()
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS teacher_subjects (
                    teacher_id INT NOT NULL,
                    subject_id INT NOT NULL,
                    PRIMARY KEY (teacher_id, subject_id),
                    FOREIGN KEY (teacher_id) REFERENCES teachers(teacher_id) ON DELETE CASCADE,
                    FOREIGN KEY (subject_id) REFERENCES subjects(subject_id) ON DELETE CASCADE
                )
            """)
            
            # Check if student_auth table exists and create if needed
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS student_auth (
                    id INT PRIMARY KEY AUTO_INCREMENT,
                    student_id INT NOT NULL,
                    password VARCHAR(255) NOT NULL,
                    account_status ENUM('active', 'inactive', 'locked') DEFAULT 'active',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    FOREIGN KEY (student_id) REFERENCES student(id) ON DELETE CASCADE
                )
            """)
            
            conn.commit()
        except mysql.connector.Error as err:
            messagebox.showerror("Database Error", f"Failed to create tables: {err}")
        finally:
            if 'conn' in locals() and conn.is_connected():
                conn.close()

    def setup_background(self):
        """Set up the background image for the window"""
        try:
            images_folder = os.path.join(os.path.dirname(__file__), "images")
            bg_image_path = os.path.join(images_folder, "bg2.jpg")
            
            if os.path.exists(bg_image_path):
                img = Image.open(bg_image_path)
                img = img.resize((1000, 700), Image.LANCZOS)
                self.bg_image = ImageTk.PhotoImage(img)
                
                bg_label = tk.Label(self.root, image=self.bg_image)
                bg_label.place(x=0, y=0, relwidth=1, relheight=1)
        except Exception as e:
            print(f"Error loading background image: {e}")

    def setup_ui(self):
        """Set up the user interface components"""
        # Main container frame
        main_frame = tk.Frame(self.root, bg="white")
        main_frame.place(relx=0.5, rely=0.5, anchor="center", width=900, height=600)
        
        # Title label
        title_lbl = tk.Label(main_frame, text="TEACHER ACCOUNT MANAGEMENT", 
                           font=("Times New Roman", 24, "bold"),
                           bg="white", fg="darkblue")
        title_lbl.pack(pady=10)
        
        # Treeview frame
        tree_frame = tk.Frame(main_frame, bg="white")
        tree_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Teacher list treeview
        self.teacher_tree = ttk.Treeview(tree_frame, columns=("id", "name", "username", "subjects", "division"), 
                                       show="headings", selectmode="browse")
        
        # Configure columns
        self.teacher_tree.heading("id", text="ID", anchor="center")
        self.teacher_tree.heading("name", text="Full Name", anchor="center")
        self.teacher_tree.heading("username", text="Username", anchor="center")
        self.teacher_tree.heading("subjects", text="Subjects", anchor="center")
        self.teacher_tree.heading("division", text="Division", anchor="center")
        
        self.teacher_tree.column("id", width=50, anchor="center")
        self.teacher_tree.column("name", width=200, anchor="w")
        self.teacher_tree.column("username", width=150, anchor="center")
        self.teacher_tree.column("subjects", width=250, anchor="w")
        self.teacher_tree.column("division", width=150, anchor="center")
        
        # Add scrollbars
        scroll_y = ttk.Scrollbar(tree_frame, orient="vertical", command=self.teacher_tree.yview)
        scroll_y.pack(side="right", fill="y")
        self.teacher_tree.configure(yscrollcommand=scroll_y.set)
        
        self.teacher_tree.pack(fill="both", expand=True)
        
        # Button frame
        btn_frame = tk.Frame(main_frame, bg="white")
        btn_frame.pack(pady=10)
        
        # Control buttons
        tk.Button(btn_frame, text="Add Teacher", command=self.add_teacher,
                font=("Helvetica", 12), bg="#4CAF50", fg="white").pack(side="left", padx=5)
        tk.Button(btn_frame, text="Edit Selected", command=self.edit_teacher,
                font=("Helvetica", 12), bg="#2196F3", fg="white").pack(side="left", padx=5)
        tk.Button(btn_frame, text="Manage Subjects", command=self.manage_subjects,
                font=("Helvetica", 12), bg="#9C27B0", fg="white").pack(side="left", padx=5)
        tk.Button(btn_frame, text="Reset Password", command=self.reset_password,
                font=("Helvetica", 12), bg="#FF9800", fg="white").pack(side="left", padx=5)
        tk.Button(btn_frame, text="Manage Students", command=self.open_student_manager,
                font=("Helvetica", 12), bg="#607D8B", fg="white").pack(side="left", padx=5)
        tk.Button(btn_frame, text="Refresh", command=self.load_teachers,
                font=("Helvetica", 12), bg="#9E9E9E", fg="white").pack(side="left", padx=5)
        tk.Button(btn_frame, text="Close", command=self.root.destroy,
                font=("Helvetica", 12), bg="#f44336", fg="white").pack(side="left", padx=5)
    
    def load_teachers(self):
        """Load teachers from database into the treeview"""
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            cursor.execute("""
                SELECT t.teacher_id, t.name, t.username, 
                       GROUP_CONCAT(s.subject_name SEPARATOR ', ') as subjects,
                       CONCAT(d.division, '-', d.subdivision) as division
                FROM teachers t
                LEFT JOIN teacher_subjects ts ON t.teacher_id = ts.teacher_id
                LEFT JOIN subjects s ON ts.subject_id = s.subject_id
                LEFT JOIN divisions d ON t.division_id = d.id
                GROUP BY t.teacher_id, t.name, t.username, d.division, d.subdivision
                ORDER BY t.teacher_id ASC
            """)
            
            # Clear existing data
            for item in self.teacher_tree.get_children():
                self.teacher_tree.delete(item)
                
            # Add teachers to treeview
            for teacher in cursor.fetchall():
                subjects = teacher['subjects'] if teacher['subjects'] else "No subjects assigned"
                division = teacher['division'] if teacher['division'] else "N/A"
                
                self.teacher_tree.insert("", "end", 
                    values=(
                        teacher['teacher_id'],
                        teacher['name'],
                        teacher['username'],
                        subjects,
                        division
                    ))
                    
        except mysql.connector.Error as err:
            messagebox.showerror("Database Error", f"Failed to load teachers: {err}")
        finally:
            if 'conn' in locals() and conn.is_connected():
                conn.close()
    
    def add_teacher(self):
        """Open window to add new teacher"""
        add_window = tk.Toplevel(self.root)
        AddTeacherWindow(add_window, self.db_config, self.load_teachers)
    
    def edit_teacher(self):
        """Open window to edit selected teacher"""
        selected = self.teacher_tree.focus()
        if not selected:
            messagebox.showwarning("Warning", "Please select a teacher first")
            return
            
        teacher_id = self.teacher_tree.item(selected)['values'][0]
        edit_window = tk.Toplevel(self.root)
        EditTeacherWindow(edit_window, self.db_config, teacher_id, self.load_teachers)
    
    def manage_subjects(self):
        """Open window to manage subjects for selected teacher"""
        selected = self.teacher_tree.focus()
        if not selected:
            messagebox.showwarning("Warning", "Please select a teacher first")
            return
            
        teacher_id = self.teacher_tree.item(selected)['values'][0]
        teacher_name = self.teacher_tree.item(selected)['values'][1]
        manage_window = tk.Toplevel(self.root)
        ManageSubjectsWindow(manage_window, self.db_config, teacher_id, teacher_name, self.load_teachers)
    
    def reset_password(self):
        """Open window to reset password for selected teacher"""
        selected = self.teacher_tree.focus()
        if not selected:
            messagebox.showwarning("Warning", "Please select a teacher first")
            return
            
        teacher_id = self.teacher_tree.item(selected)['values'][0]
        reset_window = tk.Toplevel(self.root)
        ResetPasswordWindow(reset_window, self.db_config, teacher_id)
    
    def open_student_manager(self):
        """Open the student account manager window"""
        student_window = tk.Toplevel(self.root)
        StudentAccountManager(student_window, self.db_config)

class AddTeacherWindow:
    def __init__(self, root, db_config, callback):
        self.root = root
        self.db_config = db_config
        self.callback = callback
        self.root.title("Add New Teacher")
        self.root.geometry("400x450")
        
        self.setup_ui()
    
    def setup_ui(self):
        """Set up the add teacher form"""
        main_frame = tk.Frame(self.root, padx=20, pady=20)
        main_frame.pack(fill="both", expand=True)
        
        tk.Label(main_frame, text="Full Name:").grid(row=0, column=0, sticky="w", pady=5)
        self.name_entry = tk.Entry(main_frame)
        self.name_entry.grid(row=0, column=1, sticky="ew", pady=5, padx=5)
        
        tk.Label(main_frame, text="Username:").grid(row=1, column=0, sticky="w", pady=5)
        self.username_entry = tk.Entry(main_frame)
        self.username_entry.grid(row=1, column=1, sticky="ew", pady=5, padx=5)
        
        tk.Label(main_frame, text="Temporary Password:").grid(row=2, column=0, sticky="w", pady=5)
        self.password_entry = tk.Entry(main_frame, show="*")
        self.password_entry.grid(row=2, column=1, sticky="ew", pady=5, padx=5)
        
        tk.Label(main_frame, text="Division:").grid(row=3, column=0, sticky="w", pady=5)
        self.division_var = tk.StringVar()
        divisions = self.get_divisions()
        tk.OptionMenu(main_frame, self.division_var, *divisions).grid(row=3, column=1, sticky="ew", pady=5, padx=5)
        
        tk.Button(main_frame, text="Create Account", command=self.create_account,
                bg="#4CAF50", fg="white").grid(row=4, columnspan=2, pady=10)
    
    def get_divisions(self):
        """Get list of divisions from database"""
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor()
            cursor.execute("SELECT id, division, subdivision FROM divisions ORDER BY division, subdivision")
            return [f"{row[0]} - {row[1]}-{row[2]}" for row in cursor.fetchall()]
        except mysql.connector.Error as err:
            messagebox.showerror("Error", f"Failed to load divisions: {err}")
            return []
    
    def create_account(self):
        """Create new teacher account in database"""
        name = self.name_entry.get().strip()
        username = self.username_entry.get().strip()
        password = self.password_entry.get()
        division_id = self.division_var.get().split(" - ")[0] if self.division_var.get() else None
        
        if not all([name, username, password]):
            messagebox.showwarning("Warning", "All fields are required")
            return
            
        if len(password) < 8:
            messagebox.showwarning("Warning", "Password must be at least 8 characters")
            return
            
        hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
        
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO teachers 
                (name, username, password, division_id)
                VALUES (%s, %s, %s, %s)
            """, (name, username, hashed_password, division_id))
            
            conn.commit()
            
            messagebox.showinfo("Success", "Teacher account created successfully!")
            self.root.destroy()
            
            # Refresh teacher list
            if self.callback:
                self.callback()
                
        except mysql.connector.Error as err:
            messagebox.showerror("Database Error", f"Failed to create account: {err}")
        finally:
            if 'conn' in locals() and conn.is_connected():
                conn.close()

class EditTeacherWindow:
    def __init__(self, root, db_config, teacher_id, callback):
        self.root = root
        self.db_config = db_config
        self.teacher_id = teacher_id
        self.callback = callback
        self.root.title("Edit Teacher")
        self.root.geometry("400x400")
        
        self.load_teacher_data()
        self.setup_ui()
    
    def load_teacher_data(self):
        """Load teacher data from database"""
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            cursor.execute("""
                SELECT t.*, d.id as division_id, d.division, d.subdivision
                FROM teachers t
                LEFT JOIN divisions d ON t.division_id = d.id
                WHERE t.teacher_id = %s
            """, (self.teacher_id,))
            
            self.teacher_data = cursor.fetchone()
            
            if not self.teacher_data:
                messagebox.showerror("Error", "Teacher not found")
                self.root.destroy()
                
        except mysql.connector.Error as err:
            messagebox.showerror("Database Error", f"Failed to load teacher data: {err}")
            self.root.destroy()
        finally:
            if 'conn' in locals() and conn.is_connected():
                conn.close()
    
    def setup_ui(self):
        """Set up the edit teacher form"""
        main_frame = tk.Frame(self.root, padx=20, pady=20)
        main_frame.pack(fill="both", expand=True)
        
        tk.Label(main_frame, text="Full Name:").grid(row=0, column=0, sticky="w", pady=5)
        self.name_entry = tk.Entry(main_frame)
        self.name_entry.insert(0, self.teacher_data['name'])
        self.name_entry.grid(row=0, column=1, sticky="ew", pady=5, padx=5)
        
        tk.Label(main_frame, text="Username:").grid(row=1, column=0, sticky="w", pady=5)
        self.username_entry = tk.Entry(main_frame)
        self.username_entry.insert(0, self.teacher_data['username'])
        self.username_entry.grid(row=1, column=1, sticky="ew", pady=5, padx=5)
        
        tk.Label(main_frame, text="Division:").grid(row=2, column=0, sticky="w", pady=5)
        self.division_var = tk.StringVar()
        divisions = self.get_divisions()
        
        # Set current division if exists
        if self.teacher_data.get('division_id'):
            current_division = f"{self.teacher_data['division_id']} - {self.teacher_data['division']}-{self.teacher_data['subdivision']}"
            if current_division in divisions:
                self.division_var.set(current_division)
        
        tk.OptionMenu(main_frame, self.division_var, *divisions).grid(row=2, column=1, sticky="ew", pady=5, padx=5)
        
        # Account status
        tk.Label(main_frame, text="Account Status:").grid(row=3, column=0, sticky="w", pady=5)
        self.status_var = tk.StringVar(value=self.teacher_data.get('account_status', 'active'))
        status_options = ["active", "inactive", "locked"]
        tk.OptionMenu(main_frame, self.status_var, *status_options).grid(row=3, column=1, sticky="ew", pady=5, padx=5)
        
        # Buttons
        btn_frame = tk.Frame(main_frame)
        btn_frame.grid(row=4, columnspan=2, pady=20)
        
        tk.Button(btn_frame, text="Update", command=self.update_teacher,
                bg="#2196F3", fg="white", padx=20).pack(side="left", padx=5)
        
        tk.Button(btn_frame, text="Cancel", command=self.root.destroy,
                bg="#f44336", fg="white", padx=20).pack(side="left", padx=5)
    
    def get_divisions(self):
        """Get list of divisions from database"""
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor()
            cursor.execute("SELECT id, division, subdivision FROM divisions ORDER BY division, subdivision")
            return [f"{row[0]} - {row[1]}-{row[2]}" for row in cursor.fetchall()]
        except mysql.connector.Error as err:
            messagebox.showerror("Error", f"Failed to load divisions: {err}")
            return []
    
    def update_teacher(self):
        """Update teacher information in database"""
        name = self.name_entry.get().strip()
        username = self.username_entry.get().strip()
        
        # Get division ID from string
        division_id = None
        if self.division_var.get():
            division_id = self.division_var.get().split(" - ")[0]
        
        account_status = self.status_var.get()
        
        if not all([name, username]):
            messagebox.showwarning("Warning", "Name and username are required")
            return
            
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor()
            
            cursor.execute("""
                UPDATE teachers 
                SET name = %s, username = %s, division_id = %s, account_status = %s
                WHERE teacher_id = %s
            """, (name, username, division_id, account_status, self.teacher_id))
            
            conn.commit()
            
            messagebox.showinfo("Success", "Teacher information updated successfully!")
            self.root.destroy()
            
            # Refresh teacher list
            if self.callback:
                self.callback()
                
        except mysql.connector.Error as err:
            messagebox.showerror("Database Error", f"Failed to update teacher: {err}")
        finally:
            if 'conn' in locals() and conn.is_connected():
                conn.close()

class ManageSubjectsWindow:
    def __init__(self, root, db_config, teacher_id, teacher_name, callback):
        self.root = root
        self.db_config = db_config
        self.teacher_id = teacher_id
        self.teacher_name = teacher_name
        self.callback = callback
        
        self.root.title(f"Manage Subjects - {teacher_name}")
        self.root.geometry("500x600")
        
        self.setup_ui()
        self.load_subjects()
    
    def setup_ui(self):
        """Set up the manage subjects interface"""
        main_frame = tk.Frame(self.root, padx=20, pady=20)
        main_frame.pack(fill="both", expand=True)
        
        # Teacher info
        tk.Label(main_frame, text=f"Teacher: {self.teacher_name}", font=("Arial", 14, "bold")).pack(pady=10)
        
        # Subjects list frame
        list_frame = tk.Frame(main_frame)
        list_frame.pack(fill="both", expand=True, pady=10)
        
        # Create two listboxes side by side
        tk.Label(list_frame, text="Available Subjects").grid(row=0, column=0)
        tk.Label(list_frame, text="Assigned Subjects").grid(row=0, column=1)
        
        # Available subjects
        self.available_subjects = tk.Listbox(list_frame, width=30, height=15, selectmode=tk.MULTIPLE)
        self.available_subjects.grid(row=1, column=0, padx=10)
        
        # Scrollbar for available subjects
        available_scrollbar = tk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.available_subjects.yview)
        available_scrollbar.grid(row=1, column=0, sticky="nse", padx=(0, 10))
        self.available_subjects.config(yscrollcommand=available_scrollbar.set)
        
        # Button frame
        button_frame = tk.Frame(list_frame)
        button_frame.grid(row=1, column=0, padx=10, sticky="s")
        
        # Assigned subjects
        self.assigned_subjects = tk.Listbox(list_frame, width=30, height=15, selectmode=tk.MULTIPLE)
        self.assigned_subjects.grid(row=1, column=1, padx=10)
        
        # Scrollbar for assigned subjects
        assigned_scrollbar = tk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.assigned_subjects.yview)
        assigned_scrollbar.grid(row=1, column=1, sticky="nse", padx=(0, 10))
        self.assigned_subjects.config(yscrollcommand=assigned_scrollbar.set)
        
        # Add/remove buttons
        control_frame = tk.Frame(main_frame)
        control_frame.pack(pady=10)
        
        tk.Button(control_frame, text=">>", command=self.assign_subjects, 
                width=5, bg="#4CAF50", fg="white").pack(side="left", padx=5)
        
        tk.Button(control_frame, text="<<", command=self.unassign_subjects, 
                width=5, bg="#f44336", fg="white").pack(side="left", padx=5)
        
        # Save button
        tk.Button(main_frame, text="Save Changes", command=self.save_changes,
                bg="#2196F3", fg="white", padx=20, pady=5).pack(pady=10)
    
    def load_subjects(self):
        """Load available and assigned subjects"""
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            # Get all subjects
            cursor.execute("SELECT subject_id, subject_name FROM subjects ORDER BY subject_name")
            all_subjects = cursor.fetchall()
            
            # Get assigned subjects
            cursor.execute("""
                SELECT s.subject_id, s.subject_name 
                FROM subjects s
                JOIN teacher_subjects ts ON s.subject_id = ts.subject_id
                WHERE ts.teacher_id = %s
                ORDER BY s.subject_name
            """, (self.teacher_id,))
            
            assigned_subjects = cursor.fetchall()
            
            # Store subject IDs
            self.available_subject_ids = []
            self.assigned_subject_ids = [subj['subject_id'] for subj in assigned_subjects]
            
            # Clear listboxes
            self.available_subjects.delete(0, tk.END)
            self.assigned_subjects.delete(0, tk.END)
            
            # Fill assigned subjects
            for subj in assigned_subjects:
                self.assigned_subjects.insert(tk.END, subj['subject_name'])
            
            # Fill available subjects (those not assigned)
            for subj in all_subjects:
                if subj['subject_id'] not in self.assigned_subject_ids:
                    self.available_subjects.insert(tk.END, subj['subject_name'])
                    self.available_subject_ids.append(subj['subject_id'])
            
        except mysql.connector.Error as err:
            messagebox.showerror("Database Error", f"Failed to load subjects: {err}")
        finally:
            if 'conn' in locals() and conn.is_connected():
                conn.close()
    
    def assign_subjects(self):
        """Assign selected subjects to teacher"""
        selections = self.available_subjects.curselection()
        
        if not selections:
            return
            
        # Move selected items
        for idx in reversed(selections):
            subject_name = self.available_subjects.get(idx)
            subject_id = self.available_subject_ids[idx]
            
            self.assigned_subjects.insert(tk.END, subject_name)
            self.assigned_subject_ids.append(subject_id)
            
            self.available_subjects.delete(idx)
            self.available_subject_ids.pop(idx)
    
    def unassign_subjects(self):
        """Unassign selected subjects from teacher"""
        selections = self.assigned_subjects.curselection()
        
        if not selections:
            return
            
        # Move selected items
        for idx in reversed(selections):
            subject_name = self.assigned_subjects.get(idx)
            subject_id = self.assigned_subject_ids[idx]
            
            self.available_subjects.insert(tk.END, subject_name)
            self.available_subject_ids.append(subject_id)
            
            self.assigned_subjects.delete(idx)
            self.assigned_subject_ids.pop(idx)
    
    def save_changes(self):
        """Save subject assignments to database"""
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor()
            
            # Clear existing assignments
            cursor.execute("DELETE FROM teacher_subjects WHERE teacher_id = %s", (self.teacher_id,))
            
            # Insert new assignments
            for subject_id in self.assigned_subject_ids:
                cursor.execute("""
                    INSERT INTO teacher_subjects (teacher_id, subject_id)
                    VALUES (%s, %s)
                """, (self.teacher_id, subject_id))
            
            conn.commit()
            
            messagebox.showinfo("Success", "Subject assignments updated successfully!")
            self.root.destroy()
            
            # Refresh teacher list
            if self.callback:
                self.callback()
                
        except mysql.connector.Error as err:
            messagebox.showerror("Database Error", f"Failed to update subject assignments: {err}")
        finally:
            if 'conn' in locals() and conn.is_connected():
                conn.close()

class ResetPasswordWindow:
    def __init__(self, root, db_config, teacher_id):
        self.root = root
        self.db_config = db_config
        self.teacher_id = teacher_id
        
        self.root.title("Reset Password")
        self.root.geometry("400x200")
        
        self.setup_ui()
    
    def setup_ui(self):
        """Set up the reset password interface"""
        main_frame = tk.Frame(self.root, padx=20, pady=20)
        main_frame.pack(fill="both", expand=True)
        
        tk.Label(main_frame, text="New Password:", font=("Arial", 12)).grid(row=0, column=0, sticky="w", pady=10)
        
        self.password_entry = tk.Entry(main_frame, show="*", font=("Arial", 12))
        self.password_entry.grid(row=0, column=1, sticky="ew", padx=10, pady=10)
        
        tk.Label(main_frame, text="Confirm Password:", font=("Arial", 12)).grid(row=1, column=0, sticky="w", pady=10)
        
        self.confirm_password_entry = tk.Entry(main_frame, show="*", font=("Arial", 12))
        self.confirm_password_entry.grid(row=1, column=1, sticky="ew", padx=10, pady=10)
        
        # Buttons
        btn_frame = tk.Frame(main_frame)
        btn_frame.grid(row=2, columnspan=2, pady=20)
        
        tk.Button(btn_frame, text="Reset Password", command=self.reset_password,
                bg="#FF9800", fg="white", padx=10, font=("Arial", 11)).pack(side="left", padx=10)
        
        tk.Button(btn_frame, text="Cancel", command=self.root.destroy,
                bg="#9E9E9E", fg="white", padx=10, font=("Arial", 11)).pack(side="left", padx=10)
    
    def reset_password(self):
        """Reset the teacher's password"""
        password = self.password_entry.get()
        confirm_password = self.confirm_password_entry.get()
        
        if not password or not confirm_password:
            messagebox.showwarning("Warning", "Both fields are required")
            return
            
        if password != confirm_password:
            messagebox.showwarning("Warning", "Passwords do not match")
            return
            
        if len(password) < 8:
            messagebox.showwarning("Warning", "Password must be at least 8 characters")
            return
            
        # Hash the password
        hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
        
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor()
            
            cursor.execute("""
                UPDATE teachers 
                SET password = %s
                WHERE teacher_id = %s
            """, (hashed_password, self.teacher_id))
            
            conn.commit()
            
            messagebox.showinfo("Success", "Password has been reset successfully!")
            self.root.destroy()
            
        except mysql.connector.Error as err:
            messagebox.showerror("Database Error", f"Failed to reset password: {err}")
        finally:
            if 'conn' in locals() and conn.is_connected():
                conn.close()

class StudentAccountManager:
    def __init__(self, root, db_config):
        self.root = root
        self.root.title("Student Account Management")
        self.root.geometry("1000x700")
        
        # Database configuration
        self.db_config = db_config
        
        # Check if student_auth table exists
        self.check_student_auth_table()
        
        # Load and set background image
        self.setup_background()
        
        # Setup UI components
        self.setup_ui()
        self.load_students()
    
    def check_student_auth_table(self):
        """Check if student_auth table exists and create if it doesn't"""
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor()
            
            # Check if table exists
            cursor.execute("""
                SELECT COUNT(*) 
                FROM information_schema.tables 
                WHERE table_schema = %s 
                AND table_name = %s
            """, (self.db_config["database"], "student_auth"))
            
            if cursor.fetchone()[0] == 0:
                # Table doesn't exist, create it
                cursor.execute("""
                    CREATE TABLE student_auth (
                        id INT PRIMARY KEY AUTO_INCREMENT,
                        student_id INT NOT NULL,
                        password VARCHAR(255) NOT NULL,
                        account_status ENUM('active', 'inactive', 'locked') DEFAULT 'active',
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                        FOREIGN KEY (student_id) REFERENCES student(id) ON DELETE CASCADE
                    )
                """)
                conn.commit()
                
            # Also check if account_status table has student role
            cursor.execute("""
                SELECT COLUMN_TYPE 
                FROM INFORMATION_SCHEMA.COLUMNS 
                WHERE TABLE_SCHEMA = %s 
                AND TABLE_NAME = 'account_status' 
                AND COLUMN_NAME = 'role'
            """, (self.db_config["database"],))
            
            column_type = cursor.fetchone()
            if column_type and "student" not in column_type[0]:
                # Add student role to enum
                cursor.execute("""
                    ALTER TABLE account_status 
                    MODIFY COLUMN role ENUM('admin', 'teacher', 'student')
                """)
                conn.commit()
                
        except mysql.connector.Error as err:
            messagebox.showerror("Database Error", f"Failed to check/create student_auth table: {err}")
        finally:
            if 'conn' in locals() and conn.is_connected():
                conn.close()

    def setup_background(self):
        """Set up the background image for the window"""
        try:
            images_folder = os.path.join(os.path.dirname(__file__), "images")
            bg_image_path = os.path.join(images_folder, "bg2.jpg")
            
            if os.path.exists(bg_image_path):
                img = Image.open(bg_image_path)
                img = img.resize((1000, 700), Image.LANCZOS)
                self.bg_image = ImageTk.PhotoImage(img)
                
                bg_label = tk.Label(self.root, image=self.bg_image)
                bg_label.place(x=0, y=0, relwidth=1, relheight=1)
        except Exception as e:
            print(f"Error loading background image: {e}")

    def setup_ui(self):
        """Set up the user interface components"""
        # Main container frame
        main_frame = tk.Frame(self.root, bg="white")
        main_frame.place(relx=0.5, rely=0.5, anchor="center", width=900, height=600)
        
        # Title label
        title_lbl = tk.Label(main_frame, text="STUDENT ACCOUNT MANAGEMENT", 
                           font=("Times New Roman", 24, "bold"),
                           bg="white", fg="darkblue")
        title_lbl.pack(pady=10)
        
        # Search frame
        search_frame = tk.Frame(main_frame, bg="white")
        search_frame.pack(fill="x", padx=20, pady=5)
        
        tk.Label(search_frame, text="Search by Name/Roll No:", 
                bg="white", fg="#333333").pack(side="left", padx=(0, 10))
        
        self.search_entry = tk.Entry(search_frame, width=30)
        self.search_entry.pack(side="left", padx=5)
        
        tk.Button(search_frame, text="Search", command=self.search_students,
                bg="#2196F3", fg="white").pack(side="left", padx=5)
        
        tk.Button(search_frame, text="Show All", command=self.load_students,
                bg="#9E9E9E", fg="white").pack(side="left", padx=5)
        
        # Treeview frame
        tree_frame = tk.Frame(main_frame, bg="white")
        tree_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Student list treeview
        self.student_tree = ttk.Treeview(tree_frame, 
                                       columns=("id", "name", "roll_no", "year", "division", "account_status"), 
                                       show="headings", selectmode="browse")
        
        # Configure columns
        self.student_tree.heading("id", text="ID", anchor="center")
        self.student_tree.heading("name", text="Name", anchor="center")
        self.student_tree.heading("roll_no", text="Roll No", anchor="center")
        self.student_tree.heading("year", text="Year", anchor="center")
        self.student_tree.heading("division", text="Division", anchor="center")
        self.student_tree.heading("account_status", text="Account Status", anchor="center")
        
        self.student_tree.column("id", width=50, anchor="center")
        self.student_tree.column("name", width=200, anchor="w")
        self.student_tree.column("roll_no", width=100, anchor="center")
        self.student_tree.column("year", width=80, anchor="center")
        self.student_tree.column("division", width=150, anchor="center")
        self.student_tree.column("account_status", width=120, anchor="center")
        
        # Add scrollbars
        scroll_y = ttk.Scrollbar(tree_frame, orient="vertical", command=self.student_tree.yview)
        scroll_y.pack(side="right", fill="y")
        self.student_tree.configure(yscrollcommand=scroll_y.set)
        
        self.student_tree.pack(fill="both", expand=True)
        
        # Button frame
        btn_frame = tk.Frame(main_frame, bg="white")
        btn_frame.pack(pady=10)
        
        # Control buttons
        tk.Button(btn_frame, text="Create Account", command=self.create_account,
                font=("Helvetica", 12), bg="#4CAF50", fg="white").pack(side="left", padx=5)
        
        tk.Button(btn_frame, text="Reset Password", command=self.reset_password,
                font=("Helvetica", 12), bg="#FF9800", fg="white").pack(side="left", padx=5)
                
        tk.Button(btn_frame, text="Activate Account", command=lambda: self.change_account_status("active"),
                font=("Helvetica", 12), bg="#2196F3", fg="white").pack(side="left", padx=5)
                
        tk.Button(btn_frame, text="Deactivate Account", command=lambda: self.change_account_status("inactive"),
                font=("Helvetica", 12), bg="#9C27B0", fg="white").pack(side="left", padx=5)
                
        tk.Button(btn_frame, text="Close", command=self.root.destroy,
                font=("Helvetica", 12), bg="#f44336", fg="white").pack(side="left", padx=5)
                
    def load_students(self):
        """Load students from database into the treeview"""
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            cursor.execute("""
                SELECT s.id, s.name, s.roll_no, s.year, 
                       CONCAT(d.division, '-', d.subdivision) as division,
                       COALESCE(sa.account_status, 'Not Created') as account_status
                FROM student s
                LEFT JOIN divisions d ON s.division_id = d.id
                LEFT JOIN student_auth sa ON s.id = sa.student_id
                ORDER BY s.id ASC
            """)
            
            # Clear existing data
            for item in self.student_tree.get_children():
                self.student_tree.delete(item)
                
            # Add students to treeview
            for student in cursor.fetchall():
                self.student_tree.insert("", "end", 
                    values=(
                        student['id'],
                        student['name'],
                        student['roll_no'],
                        student['year'],
                        student['division'] if student['division'] else "N/A",
                        student['account_status']
                    ))
                    
        except mysql.connector.Error as err:
            messagebox.showerror("Database Error", f"Failed to load students: {err}")
        finally:
            if 'conn' in locals() and conn.is_connected():
                conn.close()
    
    def search_students(self):
        """Search students by name or roll number"""
        search_term = self.search_entry.get().strip()
        
        if not search_term:
            self.load_students()
            return
            
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            cursor.execute("""
                SELECT s.id, s.name, s.roll_no, s.year, 
                       CONCAT(d.division, '-', d.subdivision) as division,
                       COALESCE(sa.account_status, 'Not Created') as account_status
                FROM student s
                LEFT JOIN divisions d ON s.division_id = d.id
                LEFT JOIN student_auth sa ON s.id = sa.student_id
                WHERE s.name LIKE %s OR s.roll_no LIKE %s
                ORDER BY s.name
            """, (f"%{search_term}%", f"%{search_term}%"))
            
            # Clear existing data
            for item in self.student_tree.get_children():
                self.student_tree.delete(item)
                
            # Add students to treeview
            for student in cursor.fetchall():
                self.student_tree.insert("", "end", 
                    values=(
                        student['id'],
                        student['name'],
                        student['roll_no'],
                        student['year'],
                        student['division'] if student['division'] else "N/A",
                        student['account_status']
                    ))
                    
        except mysql.connector.Error as err:
            messagebox.showerror("Database Error", f"Failed to search students: {err}")
        finally:
            if 'conn' in locals() and conn.is_connected():
                conn.close()
    
    def create_account(self):
        """Create account for selected student"""
        selected = self.student_tree.focus()
        
        if not selected:
            messagebox.showwarning("Warning", "Please select a student first")
            return
            
        student_id = self.student_tree.item(selected)['values'][0]
        student_name = self.student_tree.item(selected)['values'][1]
        roll_no = self.student_tree.item(selected)['values'][2]
        account_status = self.student_tree.item(selected)['values'][5]
        
        if account_status != "Not Created":
            messagebox.showinfo("Information", "This student already has an account")
            return
            
        # Generate a default password
        default_password = self.generate_password()
        
        # Format username as Name_roll_no
        username = f"{student_name}_{roll_no}"
        
        # Confirm account creation
        confirmation = messagebox.askyesno("Confirm Creation", 
            f"Create account for {student_name}?\n\nUsername: {username}\nPassword: {default_password}\n\n" + 
            "Note: Please ask student to change password after first login")
            
        if not confirmation:
            return
            
        # Create the account
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor()
            
            # Hash the password
            hashed_password = bcrypt.hashpw(default_password.encode('utf-8'), bcrypt.gensalt())
            
            # Insert into student_auth table
            cursor.execute("""
                INSERT INTO student_auth (student_id, password, account_status)
                VALUES (%s, %s, 'active')
            """, (student_id, hashed_password))
            
            conn.commit()
            
            messagebox.showinfo("Success", 
                f"Account created successfully!\n\nUsername: {username}\nPassword: {default_password}\n\n" + 
                "IMPORTANT: Please provide these credentials to the student")
                
            # Refresh student list
            self.load_students()
                
        except mysql.connector.Error as err:
            messagebox.showerror("Database Error", f"Failed to create account: {err}")
        finally:
            if 'conn' in locals() and conn.is_connected():
                conn.close()
    
    def reset_password(self):
        """Reset password for selected student"""
        selected = self.student_tree.focus()
        
        if not selected:
            messagebox.showwarning("Warning", "Please select a student first")
            return
            
        student_id = self.student_tree.item(selected)['values'][0]
        student_name = self.student_tree.item(selected)['values'][1]
        account_status = self.student_tree.item(selected)['values'][5]
        
        if account_status == "Not Created":
            messagebox.showinfo("Information", "This student doesn't have an account yet")
            return
            
        # Generate a new password
        new_password = self.generate_password()
        
        # Confirm password reset
        confirmation = messagebox.askyesno("Confirm Reset", 
            f"Reset password for {student_name}?\n\nNew Password: {new_password}\n\n" + 
            "Note: Please inform the student about the new password")
            
        if not confirmation:
            return
            
        # Reset the password
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor()
            
            # Hash the password
            hashed_password = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt())
            
            # Update student_auth table
            cursor.execute("""
                UPDATE student_auth 
                SET password = %s, updated_at = NOW()
                WHERE student_id = %s
            """, (hashed_password, student_id))
            
            conn.commit()
            
            messagebox.showinfo("Success", 
                f"Password reset successfully!\n\nNew Password: {new_password}\n\n" + 
                "IMPORTANT: Please provide this new password to the student")
                
        except mysql.connector.Error as err:
            messagebox.showerror("Database Error", f"Failed to reset password: {err}")
        finally:
            if 'conn' in locals() and conn.is_connected():
                conn.close()
    
    def change_account_status(self, status):
        """Change account status for selected student"""
        selected = self.student_tree.focus()
        
        if not selected:
            messagebox.showwarning("Warning", "Please select a student first")
            return
            
        student_id = self.student_tree.item(selected)['values'][0]
        student_name = self.student_tree.item(selected)['values'][1]
        account_status = self.student_tree.item(selected)['values'][5]
        
        if account_status == "Not Created":
            messagebox.showinfo("Information", "This student doesn't have an account yet")
            return
            
        # Confirm status change
        action = "activate" if status == "active" else "deactivate"
        confirmation = messagebox.askyesno("Confirm", f"Are you sure you want to {action} {student_name}'s account?")
            
        if not confirmation:
            return
            
        # Update account status
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor()
            
            # Update student_auth table
            cursor.execute("""
                UPDATE student_auth 
                SET account_status = %s, updated_at = NOW()
                WHERE student_id = %s
            """, (status, student_id))
            
            conn.commit()
            
            messagebox.showinfo("Success", f"Account has been {action}d successfully")
            
            # Refresh student list
            self.load_students()
                
        except mysql.connector.Error as err:
            messagebox.showerror("Database Error", f"Failed to update account status: {err}")
        finally:
            if 'conn' in locals() and conn.is_connected():
                conn.close()
    
    def generate_password(self):
        """Generate a random password"""
        # Generate an 8 character password with letters and numbers
        letters = string.ascii_letters + string.digits
        return ''.join(random.choice(letters) for i in range(8))

if __name__ == "__main__":
    root = tk.Tk()
    app = TeacherAccountManager(root)
    root.mainloop()