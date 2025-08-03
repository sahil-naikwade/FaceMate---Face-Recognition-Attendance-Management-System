import os
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from PIL import Image, ImageTk
import mysql.connector
from datetime import datetime
import shutil
import sv_ttk

# Import centralized modules
from config import Config
from utils import ImageLoader, ErrorHandler, UIUtils, ValidationUtils
from db_manager import db_manager

class StudentPortal:
    def __init__(self, root, user_role="teacher", user_id=None):
        self.root = root
        self.root.geometry("1400x800")
        self.root.title("Student Portal" if user_role == "student" else "Teacher Portal")
        self.root.state('zoomed')
        
        self.user_role = user_role.lower()
        self.user_id = user_id
        
        # Use centralized database configuration
        self.db_config = Config.DATABASE_CONFIG
        
        # File storage paths using config
        self.assignments_path = Config.STUDENT_PORTAL_FILES_DIR / "assignments"
        self.results_path = Config.STUDENT_PORTAL_FILES_DIR / "results"
        
        # Ensure directories exist
        self.assignments_path.mkdir(parents=True, exist_ok=True)
        self.results_path.mkdir(parents=True, exist_ok=True)
        
        # Initialize UI components
        self.subject_dict = {}
        self.setup_ui()
        self.load_subjects()
    
    def setup_ui(self):
        """Setup the main interface"""
        # Background
        try:
            img_path = os.path.join(os.path.dirname(__file__), "images", "bg.jpg")
            if os.path.exists(img_path):
                img = Image.open(img_path).resize((1530, 790), Image.LANCZOS)
                self.bg_image = ImageTk.PhotoImage(img)
                tk.Label(self.root, image=self.bg_image).place(x=0, y=0)
        except Exception as e:
            print(f"Background error: {e}")
            tk.Frame(self.root, bg="#f0f0f0").place(x=0, y=0, width=1530, height=790)
        
        # Title frame
        title_frame = tk.Frame(self.root, bg="#1e3d6b")
        title_frame.place(x=0, y=0, width=1530, height=60)
        
        title_text = "Student Portal" if self.user_role == 'student' else "Teacher Portal"
        if self.user_id:
            try:
                conn = mysql.connector.connect(**self.db_config)
                cursor = conn.cursor(dictionary=True)
                if self.user_role == 'teacher':
                    cursor.execute("SELECT name FROM teachers WHERE teacher_id = %s", (self.user_id,))
                else:
                    cursor.execute("SELECT name FROM student WHERE id = %s", (self.user_id,))
                result = cursor.fetchone()
                if result:
                    title_text += f" - {result['name']}"
                cursor.close()
                conn.close()
            except Exception as e:
                print(f"Error getting name: {e}")
        
        tk.Label(
            title_frame,
            text=title_text,
            font=("Arial", 24, "bold"),
            bg="#1e3d6b",
            fg="white"
        ).pack(pady=10)
        
        # Main container
        self.container = tk.Frame(self.root, bg="white")
        self.container.place(x=50, y=100, width=1430, height=650)
        
        # Create tabs based on user role
        self.notebook = ttk.Notebook(self.container)
        self.notebook.pack(fill=tk.BOTH, expand=True)
        
        if self.user_role == "student":
            # For students: show attendance and their assignments/results
            self.setup_attendance_tab()
            self.setup_student_assignment_tab()
            self.setup_student_result_tab()
        else:
            # For teachers/admins: show full assignment and result management
            self.setup_assignment_tab()
            self.setup_result_tab()
    
    def setup_attendance_tab(self):
        """Setup attendance tab for students"""
        self.attendance_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.attendance_tab, text="My Attendance")
        
        # Title
        title_label = tk.Label(
            self.attendance_tab,
            text="My Attendance Record",
            font=Config.FONTS["TITLE"],
            bg="white"
        )
        title_label.pack(pady=10)
        
        # Control frame for filters
        control_frame = ttk.LabelFrame(self.attendance_tab, text="Filters")
        control_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # Subject filter
        ttk.Label(control_frame, text="Subject:").grid(row=0, column=0, padx=10, pady=10, sticky=tk.W)
        self.attendance_subject_var = tk.StringVar()
        self.attendance_subject_combo = ttk.Combobox(
            control_frame, 
            textvariable=self.attendance_subject_var, 
            state="readonly", 
            width=20
        )
        self.attendance_subject_combo.grid(row=0, column=1, padx=10, pady=10, sticky=tk.W)
        self.attendance_subject_combo.bind("<<ComboboxSelected>>", self.load_student_attendance)
        
        # Date range
        ttk.Label(control_frame, text="From Date:").grid(row=0, column=2, padx=10, pady=10, sticky=tk.W)
        self.from_date_var = tk.StringVar()
        self.from_date_entry = ttk.Entry(control_frame, textvariable=self.from_date_var, width=12)
        self.from_date_entry.grid(row=0, column=3, padx=10, pady=10, sticky=tk.W)
        
        ttk.Label(control_frame, text="To Date:").grid(row=0, column=4, padx=10, pady=10, sticky=tk.W)
        self.to_date_var = tk.StringVar()
        self.to_date_entry = ttk.Entry(control_frame, textvariable=self.to_date_var, width=12)
        self.to_date_entry.grid(row=0, column=5, padx=10, pady=10, sticky=tk.W)
        
        # Refresh button
        ttk.Button(
            control_frame,
            text="Refresh",
            command=self.load_student_attendance
        ).grid(row=0, column=6, padx=20, pady=10)
        
        # Statistics frame
        stats_frame = ttk.LabelFrame(self.attendance_tab, text="Attendance Statistics")
        stats_frame.pack(fill=tk.X, padx=10, pady=10)
        
        self.total_classes_label = tk.Label(stats_frame, text="Total Classes: 0", font=Config.FONTS["BODY_BOLD"])
        self.total_classes_label.pack(side=tk.LEFT, padx=20, pady=10)
        
        self.present_label = tk.Label(stats_frame, text="Present: 0", font=Config.FONTS["BODY_BOLD"], fg="green")
        self.present_label.pack(side=tk.LEFT, padx=20, pady=10)
        
        self.absent_label = tk.Label(stats_frame, text="Absent: 0", font=Config.FONTS["BODY_BOLD"], fg="red")
        self.absent_label.pack(side=tk.LEFT, padx=20, pady=10)
        
        self.percentage_label = tk.Label(stats_frame, text="Percentage: 0%", font=Config.FONTS["BODY_BOLD"], fg="blue")
        self.percentage_label.pack(side=tk.LEFT, padx=20, pady=10)
        
        # Attendance table
        table_frame = ttk.Frame(self.attendance_tab)
        table_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Scrollbars
        y_scroll = ttk.Scrollbar(table_frame)
        y_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        x_scroll = ttk.Scrollbar(table_frame, orient=tk.HORIZONTAL)
        x_scroll.pack(side=tk.BOTTOM, fill=tk.X)
        
        # Treeview for attendance records
        self.attendance_tree = ttk.Treeview(
            table_frame,
            columns=("date", "time", "subject", "status"),
            yscrollcommand=y_scroll.set,
            xscrollcommand=x_scroll.set
        )
        
        self.attendance_tree.column("#0", width=0, stretch=tk.NO)
        self.attendance_tree.column("date", width=100, anchor=tk.CENTER)
        self.attendance_tree.column("time", width=100, anchor=tk.CENTER)
        self.attendance_tree.column("subject", width=150)
        self.attendance_tree.column("status", width=100, anchor=tk.CENTER)
        
        self.attendance_tree.heading("#0", text="")
        self.attendance_tree.heading("date", text="Date")
        self.attendance_tree.heading("time", text="Time")
        self.attendance_tree.heading("subject", text="Subject")
        self.attendance_tree.heading("status", text="Status")
        
        self.attendance_tree.pack(fill=tk.BOTH, expand=True)
        y_scroll.config(command=self.attendance_tree.yview)
        x_scroll.config(command=self.attendance_tree.xview)
    
    def setup_student_assignment_tab(self):
        """Setup assignments tab for students (view only)"""
        self.student_assignment_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.student_assignment_tab, text="Assignments")
        
        # Title
        title_label = tk.Label(
            self.student_assignment_tab,
            text="My Assignments",
            font=Config.FONTS["TITLE"],
            bg="white"
        )
        title_label.pack(pady=10)
        
        # Control frame for subject filter
        control_frame = ttk.LabelFrame(self.student_assignment_tab, text="Filters")
        control_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(control_frame, text="Subject:").grid(row=0, column=0, padx=10, pady=10, sticky=tk.W)
        self.student_assignment_subject_var = tk.StringVar()
        self.student_assignment_subject_combo = ttk.Combobox(
            control_frame, 
            textvariable=self.student_assignment_subject_var, 
            state="readonly", 
            width=20
        )
        self.student_assignment_subject_combo.grid(row=0, column=1, padx=10, pady=10, sticky=tk.W)
        self.student_assignment_subject_combo.bind("<<ComboboxSelected>>", self.load_student_assignments)
        
        # Assignments table
        table_frame = ttk.Frame(self.student_assignment_tab)
        table_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Scrollbars
        y_scroll = ttk.Scrollbar(table_frame)
        y_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        x_scroll = ttk.Scrollbar(table_frame, orient=tk.HORIZONTAL)
        x_scroll.pack(side=tk.BOTTOM, fill=tk.X)
        
        # Treeview for assignments
        self.student_assignment_tree = ttk.Treeview(
            table_frame,
            columns=("id", "title", "upload_date", "due_date", "description", "file"),
            yscrollcommand=y_scroll.set,
            xscrollcommand=x_scroll.set
        )
        
        self.student_assignment_tree.column("#0", width=0, stretch=tk.NO)
        self.student_assignment_tree.column("id", width=50, anchor=tk.CENTER)
        self.student_assignment_tree.column("title", width=200)
        self.student_assignment_tree.column("upload_date", width=100, anchor=tk.CENTER)
        self.student_assignment_tree.column("due_date", width=100, anchor=tk.CENTER)
        self.student_assignment_tree.column("description", width=250)
        self.student_assignment_tree.column("file", width=150)
        
        self.student_assignment_tree.heading("#0", text="")
        self.student_assignment_tree.heading("id", text="ID")
        self.student_assignment_tree.heading("title", text="Title")
        self.student_assignment_tree.heading("upload_date", text="Uploaded")
        self.student_assignment_tree.heading("due_date", text="Due Date")
        self.student_assignment_tree.heading("description", text="Description")
        self.student_assignment_tree.heading("file", text="File")
        
        self.student_assignment_tree.pack(fill=tk.BOTH, expand=True)
        y_scroll.config(command=self.student_assignment_tree.yview)
        x_scroll.config(command=self.student_assignment_tree.xview)
        
        # Double-click to download
        self.student_assignment_tree.bind("<Double-1>", self.download_student_assignment)
    
    def setup_student_result_tab(self):
        """Setup results tab for students (view only)"""
        self.student_result_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.student_result_tab, text="Results")
        
        # Title
        title_label = tk.Label(
            self.student_result_tab,
            text="My Results",
            font=Config.FONTS["TITLE"],
            bg="white"
        )
        title_label.pack(pady=10)
        
        # Control frame for subject filter
        control_frame = ttk.LabelFrame(self.student_result_tab, text="Filters")
        control_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(control_frame, text="Subject:").grid(row=0, column=0, padx=10, pady=10, sticky=tk.W)
        self.student_result_subject_var = tk.StringVar()
        self.student_result_subject_combo = ttk.Combobox(
            control_frame, 
            textvariable=self.student_result_subject_var, 
            state="readonly", 
            width=20
        )
        self.student_result_subject_combo.grid(row=0, column=1, padx=10, pady=10, sticky=tk.W)
        self.student_result_subject_combo.bind("<<ComboboxSelected>>", self.load_student_results)
        
        # Results table
        table_frame = ttk.Frame(self.student_result_tab)
        table_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Scrollbars
        y_scroll = ttk.Scrollbar(table_frame)
        y_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        x_scroll = ttk.Scrollbar(table_frame, orient=tk.HORIZONTAL)
        x_scroll.pack(side=tk.BOTTOM, fill=tk.X)
        
        # Treeview for results
        self.student_result_tree = ttk.Treeview(
            table_frame,
            columns=("id", "title", "upload_date", "exam_date", "description", "file"),
            yscrollcommand=y_scroll.set,
            xscrollcommand=x_scroll.set
        )
        
        self.student_result_tree.column("#0", width=0, stretch=tk.NO)
        self.student_result_tree.column("id", width=50, anchor=tk.CENTER)
        self.student_result_tree.column("title", width=200)
        self.student_result_tree.column("upload_date", width=100, anchor=tk.CENTER)
        self.student_result_tree.column("exam_date", width=100, anchor=tk.CENTER)
        self.student_result_tree.column("description", width=250)
        self.student_result_tree.column("file", width=150)
        
        self.student_result_tree.heading("#0", text="")
        self.student_result_tree.heading("id", text="ID")
        self.student_result_tree.heading("title", text="Title")
        self.student_result_tree.heading("upload_date", text="Uploaded")
        self.student_result_tree.heading("exam_date", text="Exam Date")
        self.student_result_tree.heading("description", text="Description")
        self.student_result_tree.heading("file", text="File")
        
        self.student_result_tree.pack(fill=tk.BOTH, expand=True)
        y_scroll.config(command=self.student_result_tree.yview)
        x_scroll.config(command=self.student_result_tree.xview)
        
        # Double-click to download
        self.student_result_tree.bind("<Double-1>", self.download_student_result)
    
    def setup_assignment_tab(self):
        """Setup assignments tab"""
        self.assignment_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.assignment_tab, text="Assignments")
        
        # Control Frame
        control_frame = ttk.LabelFrame(self.assignment_tab, text="Filters")
        control_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # Subject
        ttk.Label(control_frame, text="Subject:").grid(row=0, column=0, padx=10, pady=10, sticky=tk.W)
        self.subject_var = tk.StringVar()
        self.subject_combo = ttk.Combobox(control_frame, textvariable=self.subject_var, state="readonly", width=20)
        self.subject_combo.grid(row=0, column=1, padx=10, pady=10, sticky=tk.W)
        self.subject_combo.bind("<<ComboboxSelected>>", self.on_subject_selected)

        # Division
        ttk.Label(control_frame, text="Division:").grid(row=0, column=2, padx=10, pady=10, sticky=tk.W)
        self.division_var = tk.StringVar()
        self.division_combo = ttk.Combobox(control_frame, textvariable=self.division_var, state="readonly", width=10)
        self.division_combo.grid(row=0, column=3, padx=10, pady=10, sticky=tk.W)
        self.division_combo.bind("<<ComboboxSelected>>", self.update_subdivisions)
        
        # Subdivision
        ttk.Label(control_frame, text="Subdivision:").grid(row=0, column=4, padx=10, pady=10, sticky=tk.W)
        self.subdivision_var = tk.StringVar()
        self.subdivision_combo = ttk.Combobox(control_frame, textvariable=self.subdivision_var, state="readonly", width=10)
        self.subdivision_combo.grid(row=0, column=5, padx=10, pady=10, sticky=tk.W)
        self.subdivision_combo.bind("<<ComboboxSelected>>", self.load_students)
        
        # Buttons
        button_frame = ttk.Frame(control_frame)
        button_frame.grid(row=0, column=6, padx=20, pady=5)
        
        self.upload_assign_btn = ttk.Button(
            button_frame,
            text="Upload Assignment",
            command=self.upload_assignment,
            style="Accent.TButton"
        )
        self.upload_assign_btn.pack(side=tk.LEFT, padx=5)
        
        self.delete_assign_btn = ttk.Button(
            button_frame,
            text="Delete Selected",
            command=self.delete_assignment
        )
        self.delete_assign_btn.pack(side=tk.LEFT, padx=5)
        
        if self.user_role == 'student':
            self.upload_assign_btn.config(state=tk.DISABLED)
            self.delete_assign_btn.config(state=tk.DISABLED)
        
        # Panel with two sections
        panel_frame = ttk.Frame(self.assignment_tab)
        panel_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Students frame
        student_frame = ttk.LabelFrame(panel_frame, text="Students")
        student_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        
        # Student treeview
        student_scroll = ttk.Scrollbar(student_frame)
        student_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.student_tree = ttk.Treeview(
            student_frame,
            columns=("id", "name", "roll_no", "year"),
            yscrollcommand=student_scroll.set,
            selectmode="browse"
        )
        self.student_tree.column("#0", width=0, stretch=tk.NO)
        self.student_tree.column("id", width=50, anchor=tk.CENTER)
        self.student_tree.column("name", width=150)
        self.student_tree.column("roll_no", width=100, anchor=tk.CENTER)
        self.student_tree.column("year", width=50, anchor=tk.CENTER)
        
        self.student_tree.heading("#0", text="")
        self.student_tree.heading("id", text="ID")
        self.student_tree.heading("name", text="Name")
        self.student_tree.heading("roll_no", text="Roll No")
        self.student_tree.heading("year", text="Year")
        
        self.student_tree.pack(fill=tk.BOTH, expand=True)
        student_scroll.config(command=self.student_tree.yview)
        
        # Assignments frame
        assign_frame = ttk.LabelFrame(panel_frame, text="Assignments")
        assign_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5, 0))
        
        # Assignments treeview
        y_scroll = ttk.Scrollbar(assign_frame)
        y_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        x_scroll = ttk.Scrollbar(assign_frame, orient=tk.HORIZONTAL)
        x_scroll.pack(side=tk.BOTTOM, fill=tk.X)
        
        self.assignment_tree = ttk.Treeview(
            assign_frame,
            columns=("id", "title", "upload_date", "due_date", "description", "file"),
            yscrollcommand=y_scroll.set,
            xscrollcommand=x_scroll.set
        )
        self.assignment_tree.column("#0", width=0, stretch=tk.NO)
        self.assignment_tree.column("id", width=50, anchor=tk.CENTER)
        self.assignment_tree.column("title", width=200)
        self.assignment_tree.column("upload_date", width=100, anchor=tk.CENTER)
        self.assignment_tree.column("due_date", width=100, anchor=tk.CENTER)
        self.assignment_tree.column("description", width=250)
        self.assignment_tree.column("file", width=150)
        
        self.assignment_tree.heading("#0", text="")
        self.assignment_tree.heading("id", text="ID")
        self.assignment_tree.heading("title", text="Title")
        self.assignment_tree.heading("upload_date", text="Uploaded")
        self.assignment_tree.heading("due_date", text="Due Date")
        self.assignment_tree.heading("description", text="Description")
        self.assignment_tree.heading("file", text="File")
        
        self.assignment_tree.pack(fill=tk.BOTH, expand=True)
        y_scroll.config(command=self.assignment_tree.yview)
        x_scroll.config(command=self.assignment_tree.xview)
        
        self.assignment_tree.bind("<Double-1>", self.download_assignment)
    
    def setup_result_tab(self):
        """Setup results tab"""
        self.result_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.result_tab, text="Results")
        
        # Control Frame
        control_frame = ttk.LabelFrame(self.result_tab, text="Filters")
        control_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # Subject
        ttk.Label(control_frame, text="Subject:").grid(row=0, column=0, padx=10, pady=10, sticky=tk.W)
        self.result_subject_var = tk.StringVar()
        self.result_subject_combo = ttk.Combobox(control_frame, textvariable=self.result_subject_var, state="readonly", width=20)
        self.result_subject_combo.grid(row=0, column=1, padx=10, pady=10, sticky=tk.W)
        self.result_subject_combo.bind("<<ComboboxSelected>>", self.on_result_subject_selected)
        
        # Division
        ttk.Label(control_frame, text="Division:").grid(row=0, column=2, padx=10, pady=10, sticky=tk.W)
        self.result_division_var = tk.StringVar()
        self.result_division_combo = ttk.Combobox(control_frame, textvariable=self.result_division_var, state="readonly", width=10)
        self.result_division_combo.grid(row=0, column=3, padx=10, pady=10, sticky=tk.W)
        self.result_division_combo.bind("<<ComboboxSelected>>", self.update_result_subdivisions)
        
        # Subdivision
        ttk.Label(control_frame, text="Subdivision:").grid(row=0, column=4, padx=10, pady=10, sticky=tk.W)
        self.result_subdivision_var = tk.StringVar()
        self.result_subdivision_combo = ttk.Combobox(control_frame, textvariable=self.result_subdivision_var, state="readonly", width=10)
        self.result_subdivision_combo.grid(row=0, column=5, padx=10, pady=10, sticky=tk.W)
        self.result_subdivision_combo.bind("<<ComboboxSelected>>", self.load_result_students)
        
        # Buttons
        button_frame = ttk.Frame(control_frame)
        button_frame.grid(row=0, column=6, padx=20, pady=5)
        
        self.upload_result_btn = ttk.Button(
            button_frame,
            text="Upload Result",
            command=self.upload_result,
            style="Accent.TButton"
        )
        self.upload_result_btn.pack(side=tk.LEFT, padx=5)
        
        self.delete_result_btn = ttk.Button(
            button_frame,
            text="Delete Selected",
            command=self.delete_result
        )
        self.delete_result_btn.pack(side=tk.LEFT, padx=5)
        
        if self.user_role == 'student':
            self.upload_result_btn.config(state=tk.DISABLED)
            self.delete_result_btn.config(state=tk.DISABLED)
        
        # Panel with two sections
        panel_frame = ttk.Frame(self.result_tab)
        panel_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Students frame
        student_frame = ttk.LabelFrame(panel_frame, text="Students")
        student_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        
        # Student treeview
        student_scroll = ttk.Scrollbar(student_frame)
        student_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.result_student_tree = ttk.Treeview(
            student_frame,
            columns=("id", "name", "roll_no", "year"),
            yscrollcommand=student_scroll.set,
            selectmode="browse"
        )
        self.result_student_tree.column("#0", width=0, stretch=tk.NO)
        self.result_student_tree.column("id", width=50, anchor=tk.CENTER)
        self.result_student_tree.column("name", width=150)
        self.result_student_tree.column("roll_no", width=100, anchor=tk.CENTER)
        self.result_student_tree.column("year", width=50, anchor=tk.CENTER)
        
        self.result_student_tree.heading("#0", text="")
        self.result_student_tree.heading("id", text="ID")
        self.result_student_tree.heading("name", text="Name")
        self.result_student_tree.heading("roll_no", text="Roll No")
        self.result_student_tree.heading("year", text="Year")
        
        self.result_student_tree.pack(fill=tk.BOTH, expand=True)
        student_scroll.config(command=self.result_student_tree.yview)
        
        # Results frame
        result_frame = ttk.LabelFrame(panel_frame, text="Results")
        result_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5, 0))
        
        # Results treeview
        y_scroll = ttk.Scrollbar(result_frame)
        y_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        x_scroll = ttk.Scrollbar(result_frame, orient=tk.HORIZONTAL)
        x_scroll.pack(side=tk.BOTTOM, fill=tk.X)
        
        self.result_tree = ttk.Treeview(
            result_frame,
            columns=("id", "title", "upload_date", "exam_date", "description", "file"),
            yscrollcommand=y_scroll.set,
            xscrollcommand=x_scroll.set
        )
        self.result_tree.column("#0", width=0, stretch=tk.NO)
        self.result_tree.column("id", width=50, anchor=tk.CENTER)
        self.result_tree.column("title", width=200)
        self.result_tree.column("upload_date", width=100, anchor=tk.CENTER)
        self.result_tree.column("exam_date", width=100, anchor=tk.CENTER)
        self.result_tree.column("description", width=250)
        self.result_tree.column("file", width=150)
        
        self.result_tree.heading("#0", text="")
        self.result_tree.heading("id", text="ID")
        self.result_tree.heading("title", text="Title")
        self.result_tree.heading("upload_date", text="Uploaded")
        self.result_tree.heading("exam_date", text="Exam Date")
        self.result_tree.heading("description", text="Description")
        self.result_tree.heading("file", text="File")
        
        self.result_tree.pack(fill=tk.BOTH, expand=True)
        y_scroll.config(command=self.result_tree.yview)
        x_scroll.config(command=self.result_tree.xview)
        
        self.result_tree.bind("<Double-1>", self.download_result)

    def load_subjects(self):
        """Load subjects based on user role"""
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor()
            
            self.subject_dict = {}
            
            if self.user_role == "admin":
                cursor.execute("SELECT subject_id, subject_name FROM subjects ORDER BY subject_name")
                subjects = cursor.fetchall()
            elif self.user_role == "teacher" and self.user_id is not None:
                cursor.execute("""
                    SELECT s.subject_id, s.subject_name 
                    FROM subjects s
                    JOIN teacher_subjects ts ON s.subject_id = ts.subject_id
                    WHERE ts.teacher_id = %s
                    ORDER BY s.subject_name
                """, (self.user_id,))
                subjects = cursor.fetchall()
            elif self.user_role == "student" and self.user_id is not None:
                cursor.execute("""
                    SELECT DISTINCT s.subject_id, s.subject_name 
                    FROM subjects s
                    JOIN attendance a ON s.subject_id = a.subject_id
                    WHERE a.student_id = %s
                    ORDER BY s.subject_name
                """, (self.user_id,))
                subjects = cursor.fetchall()
            else:
                subjects = []
            
            subject_names = []
            for subj_id, subj_name in subjects:
                subject_names.append(subj_name)
                self.subject_dict[subj_name] = subj_id
            
            if self.user_role == "student":
                # For students, populate student-specific combos
                self.attendance_subject_combo['values'] = ["All Subjects"] + subject_names
                self.student_assignment_subject_combo['values'] = ["All Subjects"] + subject_names
                self.student_result_subject_combo['values'] = ["All Subjects"] + subject_names
                
                if subject_names:
                    self.attendance_subject_combo.current(0)
                    self.student_assignment_subject_combo.current(0)
                    self.student_result_subject_combo.current(0)
                    self.load_student_attendance()
                    self.load_student_assignments()
                    self.load_student_results()
            else:
                # For teachers/admins, populate teacher combos
                self.subject_combo['values'] = subject_names
                self.result_subject_combo['values'] = subject_names
                
                if subject_names:
                    self.subject_combo.current(0)
                    self.result_subject_combo.current(0)
                    self.on_subject_selected()
                    self.on_result_subject_selected()
                else:
                    messagebox.showinfo("No Subjects", "No subjects found for this user.")
            
        except Exception as e:
            messagebox.showerror("Database Error", f"Error loading subjects: {str(e)}")
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()

    def on_subject_selected(self, event=None):
        """Handle subject selection in assignments tab"""
        subject = self.subject_var.get()
        if not subject:
            return
            
        subject_id = self.subject_dict.get(subject)
        if not subject_id:
            return
            
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor()
            
            cursor.execute("SELECT DISTINCT division FROM student WHERE division IS NOT NULL ORDER BY division")
            divisions = [row[0] for row in cursor.fetchall()]
            
            divisions = ["All Divisions"] + divisions
            self.division_combo['values'] = divisions
            
            if divisions:
                self.division_combo.current(0)
                self.update_subdivisions()
            else:
                self.division_var.set("")
                self.subdivision_combo['values'] = []
                self.subdivision_var.set("")
                
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load divisions: {str(e)}")
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()

    def on_result_subject_selected(self, event=None):
        """Handle subject selection in results tab"""
        subject = self.result_subject_var.get()
        if not subject:
            return
            
        subject_id = self.subject_dict.get(subject)
        if not subject_id:
            return
            
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor()
            
            cursor.execute("SELECT DISTINCT division FROM student WHERE division IS NOT NULL ORDER BY division")
            divisions = [row[0] for row in cursor.fetchall()]
            
            divisions = ["All Divisions"] + divisions
            self.result_division_combo['values'] = divisions
            
            if divisions:
                self.result_division_combo.current(0)
                self.update_result_subdivisions()
            else:
                self.result_division_var.set("")
                self.result_subdivision_combo['values'] = []
                self.result_subdivision_var.set("")
                
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load divisions: {str(e)}")
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()

    def update_subdivisions(self, event=None):
        """Update subdivisions for assignments tab"""
        division = self.division_var.get()
        if not division:
            return
            
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor()
            
            if division == "All Divisions":
                cursor.execute("SELECT DISTINCT subdivision FROM student WHERE subdivision IS NOT NULL ORDER BY subdivision")
            else:
                cursor.execute(
                    "SELECT DISTINCT subdivision FROM student WHERE division = %s AND subdivision IS NOT NULL ORDER BY subdivision",
                    (division,)
                )
            
            subdivisions = [row[0] for row in cursor.fetchall()]
            subdivisions = ["All Subdivisions"] + subdivisions
            
            self.subdivision_combo['values'] = subdivisions
            
            if subdivisions:
                self.subdivision_combo.current(0)
                self.load_students()
            else:
                self.subdivision_var.set("")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load subdivisions: {str(e)}")
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()

    def update_result_subdivisions(self, event=None):
        """Update subdivisions for results tab"""
        division = self.result_division_var.get()
        if not division:
            return
            
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor()
            
            if division == "All Divisions":
                cursor.execute("SELECT DISTINCT subdivision FROM student WHERE subdivision IS NOT NULL ORDER BY subdivision")
            else:
                cursor.execute(
                    "SELECT DISTINCT subdivision FROM student WHERE division = %s AND subdivision IS NOT NULL ORDER BY subdivision",
                    (division,)
                )
                
            subdivisions = [row[0] for row in cursor.fetchall()]
            subdivisions = ["All Subdivisions"] + subdivisions
            
            self.result_subdivision_combo['values'] = subdivisions
            
            if subdivisions:
                self.result_subdivision_combo.current(0)
                self.load_result_students()
            else:
                self.result_subdivision_var.set("")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load subdivisions: {str(e)}")
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()

    def load_students(self):
        """Load students for assignments tab"""
        # Clear existing data
        for item in self.student_tree.get_children():
            self.student_tree.delete(item)
            
        for item in self.assignment_tree.get_children():
            self.assignment_tree.delete(item)
            
        division = self.division_var.get()
        subdivision = self.subdivision_var.get()
        
        if not division or not subdivision:
            return
            
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            query = "SELECT id, name, roll_no, year FROM student WHERE 1=1"
            params = []
            
            if division != "All Divisions":
                query += " AND division = %s"
                params.append(division)
                
            if subdivision != "All Subdivisions":
                query += " AND subdivision = %s"
                params.append(subdivision)
                
            query += " ORDER BY roll_no"
            
            cursor.execute(query, tuple(params))
            students = cursor.fetchall()
            
            for student in students:
                self.student_tree.insert("", tk.END, values=(
                    student['id'],
                    student['name'],
                    student['roll_no'],
                    student['year']
                ))
                
            self.load_assignments()
                
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load students: {str(e)}")
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()

    def load_result_students(self):
        """Load students for results tab"""
        # Clear existing data
        for item in self.result_student_tree.get_children():
            self.result_student_tree.delete(item)
            
        for item in self.result_tree.get_children():
            self.result_tree.delete(item)
            
        division = self.result_division_var.get()
        subdivision = self.result_subdivision_var.get()
        
        if not division or not subdivision:
            return
            
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            query = "SELECT id, name, roll_no, year FROM student WHERE 1=1"
            params = []
            
            if division != "All Divisions":
                query += " AND division = %s"
                params.append(division)
                
            if subdivision != "All Subdivisions":
                query += " AND subdivision = %s"
                params.append(subdivision)
                
            query += " ORDER BY roll_no"
            
            cursor.execute(query, tuple(params))
            students = cursor.fetchall()
            
            for student in students:
                self.result_student_tree.insert("", tk.END, values=(
                    student['id'],
                    student['name'],
                    student['roll_no'],
                    student['year']
                ))
                
            self.load_results()
                
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load students: {str(e)}")
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()

    def load_assignments(self):
        """Load assignments for current filters"""
        for item in self.assignment_tree.get_children():
            self.assignment_tree.delete(item)
            
        subject = self.subject_var.get()
        division = self.division_var.get()
        subdivision = self.subdivision_var.get()
        
        if not subject or not division or not subdivision:
            return
        
        subject_id = self.subject_dict.get(subject)
        if not subject_id:
            return
            
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            query = """
                SELECT a.id, a.title, a.description, a.file_path, 
                       a.date_uploaded, a.due_date
                FROM assignments a
                WHERE a.subject_id = %s
            """
            params = [subject_id]
            
            if division != "All Divisions":
                query += " AND a.division = %s"
                params.append(division)
                
            if subdivision != "All Subdivisions":
                query += " AND a.subdivision = %s"
                params.append(subdivision)
                
            query += " ORDER BY a.date_uploaded DESC"
            
            cursor.execute(query, tuple(params))
            assignments = cursor.fetchall()
            
            for assignment in assignments:
                upload_date = assignment['date_uploaded'].strftime('%d-%m-%Y')
                due_date = assignment['due_date'].strftime('%d-%m-%Y') if assignment['due_date'] else "N/A"
                filename = os.path.basename(assignment['file_path']) if assignment['file_path'] else "No file"
                
                self.assignment_tree.insert("", tk.END, values=(
                    assignment['id'],
                    assignment['title'],
                    upload_date,
                    due_date,
                    assignment['description'],
                    filename
                ))
                
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load assignments: {str(e)}")
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()

    def load_results(self):
        """Load results for current filters"""
        for item in self.result_tree.get_children():
            self.result_tree.delete(item)
            
        subject = self.result_subject_var.get()
        division = self.result_division_var.get()
        subdivision = self.result_subdivision_var.get()
        
        if not subject or not division or not subdivision:
            return
        
        subject_id = self.subject_dict.get(subject)
        if not subject_id:
            return
            
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            query = """
                SELECT r.id, r.title, r.description, r.file_path, 
                       r.date_uploaded, r.exam_date
                FROM results r
                WHERE r.subject_id = %s
            """
            params = [subject_id]
            
            if division != "All Divisions":
                query += " AND r.division = %s"
                params.append(division)
                
            if subdivision != "All Subdivisions":
                query += " AND r.subdivision = %s"
                params.append(subdivision)
                
            query += " ORDER BY r.date_uploaded DESC"
            
            cursor.execute(query, tuple(params))
            results = cursor.fetchall()
            
            for result in results:
                upload_date = result['date_uploaded'].strftime('%d-%m-%Y')
                exam_date = result['exam_date'].strftime('%d-%m-%Y') if result['exam_date'] else "N/A"
                filename = os.path.basename(result['file_path']) if result['file_path'] else "No file"
                
                self.result_tree.insert("", tk.END, values=(
                    result['id'],
                    result['title'],
                    upload_date,
                    exam_date,
                    result['description'],
                    filename
                ))
                
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load results: {str(e)}")
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()

    def upload_assignment(self):
        """Upload a new assignment"""
        if not self.subject_var.get() or not self.division_var.get() or not self.subdivision_var.get():
            messagebox.showerror("Error", "Please select subject, division, and subdivision")
            return
            
        # Get assignment details
        dialog = tk.Toplevel(self.root)
        dialog.title("Upload Assignment")
        dialog.geometry("500x400")
        dialog.transient(self.root)
        dialog.grab_set()
        
        tk.Label(dialog, text="Title:").grid(row=0, column=0, padx=10, pady=10, sticky="w")
        title_entry = ttk.Entry(dialog, width=40)
        title_entry.grid(row=0, column=1, padx=10, pady=10)
        
        tk.Label(dialog, text="Description:").grid(row=1, column=0, padx=10, pady=10, sticky="w")
        desc_text = tk.Text(dialog, width=40, height=5)
        desc_text.grid(row=1, column=1, padx=10, pady=10)
        
        tk.Label(dialog, text="Due Date (YYYY-MM-DD):").grid(row=2, column=0, padx=10, pady=10, sticky="w")
        due_date_entry = ttk.Entry(dialog, width=40)
        due_date_entry.grid(row=2, column=1, padx=10, pady=10)
        
        file_path = tk.StringVar()
        tk.Label(dialog, text="File:").grid(row=3, column=0, padx=10, pady=10, sticky="w")
        file_frame = ttk.Frame(dialog)
        file_frame.grid(row=3, column=1, padx=10, pady=10, sticky="w")
        
        file_label = ttk.Label(file_frame, text="No file selected", width=25)
        file_label.pack(side=tk.LEFT, padx=(0, 10))
        
        def select_file():
            selected_file = filedialog.askopenfilename(
                title="Select Assignment File",
                filetypes=(("PDF files", "*.pdf"), ("Word files", "*.docx"), ("All files", "*.*"))
            )
            if selected_file:
                file_path.set(selected_file)
                file_label.config(text=os.path.basename(selected_file))
        
        ttk.Button(file_frame, text="Browse", command=select_file).pack(side=tk.LEFT)
        
        def save_assignment():
            title = title_entry.get().strip()
            description = desc_text.get("1.0", tk.END).strip()
            due_date_str = due_date_entry.get().strip()
            
            if not title:
                messagebox.showerror("Error", "Please enter a title for the assignment")
                return
                
            due_date = None
            if due_date_str:
                try:
                    due_date = datetime.strptime(due_date_str, "%Y-%m-%d").date()
                except ValueError:
                    messagebox.showerror("Error", "Invalid date format. Please use YYYY-MM-DD.")
                    return
            
            # Get selected information
            subject_id = self.subject_dict.get(self.subject_var.get())
            division = self.division_var.get()
            subdivision = self.subdivision_var.get()
            
            # Process file if provided
            final_file_path = None
            if file_path.get():
                try:
                    os.makedirs(str(self.assignments_path), exist_ok=True)
                    original_filename = os.path.basename(file_path.get())
                    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
                    new_filename = f"{timestamp}_{original_filename}"
                    final_file_path = str(self.assignments_path / new_filename)
                    shutil.copy2(file_path.get(), final_file_path)
                except Exception as e:
                    messagebox.showerror("File Error", f"Error saving file: {str(e)}")
                    return
            
            # Insert into database
            try:
                conn = mysql.connector.connect(**self.db_config)
                cursor = conn.cursor()
                
                query = """
                INSERT INTO assignments 
                (subject_id, title, description, file_path, date_uploaded, due_date,
                 division, subdivision, uploaded_by) 
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """
                values = (
                    subject_id,
                    title,
                    description,
                    final_file_path,
                    datetime.now(),
                    due_date,
                    division,
                    subdivision,
                    self.user_id
                )
                cursor.execute(query, values)
                conn.commit()
                
                messagebox.showinfo("Success", "Assignment uploaded successfully!")
                dialog.destroy()
                self.load_assignments()
                
            except Exception as e:
                messagebox.showerror("Database Error", f"Error saving assignment: {str(e)}")
            finally:
                if 'conn' in locals() and conn.is_connected():
                    cursor.close()
                    conn.close()
        
        btn_frame = ttk.Frame(dialog)
        btn_frame.grid(row=4, column=0, columnspan=2, pady=20)
        
        ttk.Button(btn_frame, text="Cancel", command=dialog.destroy).pack(side=tk.LEFT, padx=10)
        ttk.Button(btn_frame, text="Save", command=save_assignment, style="Accent.TButton").pack(side=tk.LEFT, padx=10)

    def delete_assignment(self):
        """Delete selected assignment"""
        selected = self.assignment_tree.selection()
        if not selected:
            messagebox.showerror("Error", "Please select an assignment to delete")
            return
            
        item = self.assignment_tree.item(selected)
        assignment_id = item['values'][0]
        
        confirm = messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this assignment?")
        if not confirm:
            return
            
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            # Get file path before deletion
            cursor.execute("SELECT file_path FROM assignments WHERE id = %s", (assignment_id,))
            result = cursor.fetchone()
            file_path = result['file_path'] if result and result['file_path'] else None
            
            # Delete from database
            cursor.execute("DELETE FROM assignments WHERE id = %s", (assignment_id,))
            conn.commit()
            
            # Delete file if it exists
            if file_path and os.path.exists(file_path):
                try:
                    os.remove(file_path)
                except Exception as e:
                    print(f"Warning: Could not delete file {file_path}: {e}")
            
            self.load_assignments()
            messagebox.showinfo("Success", "Assignment deleted successfully!")
            
        except Exception as e:
            messagebox.showerror("Database Error", f"Error deleting assignment: {str(e)}")
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()

    def download_assignment(self, event):
        """Download selected assignment file"""
        selected = self.assignment_tree.selection()
        if not selected:
            return
            
        item = self.assignment_tree.item(selected)
        assignment_id = item['values'][0]
        
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            cursor.execute("SELECT file_path, title FROM assignments WHERE id = %s", (assignment_id,))
            result = cursor.fetchone()
            
            if result and result['file_path'] and os.path.exists(result['file_path']):
                file_path = result['file_path']
                file_name = os.path.basename(file_path)
                
                save_path = filedialog.asksaveasfilename(
                    initialfile=file_name,
                    defaultextension=os.path.splitext(file_name)[1],
                    filetypes=(("All files", "*.*"),)
                )
                
                if save_path:
                    shutil.copy2(file_path, save_path)
                    messagebox.showinfo("Success", f"File saved to {save_path}")
            else:
                messagebox.showerror("Error", "No file available for this assignment")
            
        except Exception as e:
            messagebox.showerror("Error", f"Error downloading file: {str(e)}")
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()

    def upload_result(self):
        """Upload a new result"""
        if not self.result_subject_var.get() or not self.result_division_var.get() or not self.result_subdivision_var.get():
            messagebox.showerror("Error", "Please select subject, division, and subdivision")
            return
            
        # Get result details
        dialog = tk.Toplevel(self.root)
        dialog.title("Upload Result")
        dialog.geometry("500x400")
        dialog.transient(self.root)
        dialog.grab_set()
        
        tk.Label(dialog, text="Title:").grid(row=0, column=0, padx=10, pady=10, sticky="w")
        title_entry = ttk.Entry(dialog, width=40)
        title_entry.grid(row=0, column=1, padx=10, pady=10)
        
        tk.Label(dialog, text="Description:").grid(row=1, column=0, padx=10, pady=10, sticky="w")
        desc_text = tk.Text(dialog, width=40, height=5)
        desc_text.grid(row=1, column=1, padx=10, pady=10)
        
        tk.Label(dialog, text="Exam Date (YYYY-MM-DD):").grid(row=2, column=0, padx=10, pady=10, sticky="w")
        exam_date_entry = ttk.Entry(dialog, width=40)
        exam_date_entry.grid(row=2, column=1, padx=10, pady=10)
        
        file_path = tk.StringVar()
        tk.Label(dialog, text="File:").grid(row=3, column=0, padx=10, pady=10, sticky="w")
        file_frame = ttk.Frame(dialog)
        file_frame.grid(row=3, column=1, padx=10, pady=10, sticky="w")
        
        file_label = ttk.Label(file_frame, text="No file selected", width=25)
        file_label.pack(side=tk.LEFT, padx=(0, 10))
        
        def select_file():
            selected_file = filedialog.askopenfilename(
                title="Select Result File",
                filetypes=(("PDF files", "*.pdf"), ("Excel files", "*.xlsx"), ("CSV files", "*.csv"), ("All files", "*.*"))
            )
            if selected_file:
                file_path.set(selected_file)
                file_label.config(text=os.path.basename(selected_file))
        
        ttk.Button(file_frame, text="Browse", command=select_file).pack(side=tk.LEFT)
        
        def save_result():
            title = title_entry.get().strip()
            description = desc_text.get("1.0", tk.END).strip()
            exam_date_str = exam_date_entry.get().strip()
            
            if not title:
                messagebox.showerror("Error", "Please enter a title for the result")
                return
                
            exam_date = None
            if exam_date_str:
                try:
                    exam_date = datetime.strptime(exam_date_str, "%Y-%m-%d").date()
                except ValueError:
                    messagebox.showerror("Error", "Invalid date format. Please use YYYY-MM-DD.")
                    return
            
            # Get selected information
            subject_id = self.subject_dict.get(self.result_subject_var.get())
            division = self.result_division_var.get()
            subdivision = self.result_subdivision_var.get()
            
            # Process file if provided
            final_file_path = None
            if file_path.get():
                try:
                    os.makedirs(str(self.results_path), exist_ok=True)
                    original_filename = os.path.basename(file_path.get())
                    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
                    new_filename = f"{timestamp}_{original_filename}"
                    final_file_path = str(self.results_path / new_filename)
                    shutil.copy2(file_path.get(), final_file_path)
                except Exception as e:
                    messagebox.showerror("File Error", f"Error saving file: {str(e)}")
                    return
            
            # Insert into database
            try:
                conn = mysql.connector.connect(**self.db_config)
                cursor = conn.cursor()
                
                query = """
                INSERT INTO results 
                (subject_id, title, description, file_path, date_uploaded, exam_date,
                 division, subdivision, uploaded_by) 
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """
                values = (
                    subject_id,
                    title,
                    description,
                    final_file_path,
                    datetime.now(),
                    exam_date,
                    division,
                    subdivision,
                    self.user_id
                )
                cursor.execute(query, values)
                conn.commit()
                
                messagebox.showinfo("Success", "Result uploaded successfully!")
                dialog.destroy()
                self.load_results()
                
            except Exception as e:
                messagebox.showerror("Database Error", f"Error saving result: {str(e)}")
            finally:
                if 'conn' in locals() and conn.is_connected():
                    cursor.close()
                    conn.close()
        
        btn_frame = ttk.Frame(dialog)
        btn_frame.grid(row=4, column=0, columnspan=2, pady=20)
        
        ttk.Button(btn_frame, text="Cancel", command=dialog.destroy).pack(side=tk.LEFT, padx=10)
        ttk.Button(btn_frame, text="Save", command=save_result, style="Accent.TButton").pack(side=tk.LEFT, padx=10)

    def delete_result(self):
        """Delete selected result"""
        selected = self.result_tree.selection()
        if not selected:
            messagebox.showerror("Error", "Please select a result to delete")
            return
            
        item = self.result_tree.item(selected)
        result_id = item['values'][0]
        
        confirm = messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this result?")
        if not confirm:
            return
            
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            # Get file path before deletion
            cursor.execute("SELECT file_path FROM results WHERE id = %s", (result_id,))
            result = cursor.fetchone()
            file_path = result['file_path'] if result and result['file_path'] else None
            
            # Delete from database
            cursor.execute("DELETE FROM results WHERE id = %s", (result_id,))
            conn.commit()
            
            # Delete file if it exists
            if file_path and os.path.exists(file_path):
                try:
                    os.remove(file_path)
                except Exception as e:
                    print(f"Warning: Could not delete file {file_path}: {e}")
            
            self.load_results()
            messagebox.showinfo("Success", "Result deleted successfully!")
            
        except Exception as e:
            messagebox.showerror("Database Error", f"Error deleting result: {str(e)}")
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()

    def download_result(self, event):
        """Download selected result file"""
        selected = self.result_tree.selection()
        if not selected:
            return
            
        item = self.result_tree.item(selected)
        result_id = item['values'][0]
        
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            cursor.execute("SELECT file_path, title FROM results WHERE id = %s", (result_id,))
            result = cursor.fetchone()
            
            if result and result['file_path'] and os.path.exists(result['file_path']):
                file_path = result['file_path']
                file_name = os.path.basename(file_path)
                
                save_path = filedialog.asksaveasfilename(
                    initialfile=file_name,
                    defaultextension=os.path.splitext(file_name)[1],
                    filetypes=(("All files", "*.*"),)
                )
                
                if save_path:
                    shutil.copy2(file_path, save_path)
                    messagebox.showinfo("Success", f"File saved to {save_path}")
            else:
                messagebox.showerror("Error", "No file available for this result")
            
        except Exception as e:
            messagebox.showerror("Error", f"Error downloading file: {str(e)}")
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()
    
    def load_student_attendance(self, event=None):
        """Load attendance records for the logged-in student"""
        if self.user_role != "student" or not self.user_id:
            return
            
        # Clear existing data
        for item in self.attendance_tree.get_children():
            self.attendance_tree.delete(item)
            
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            # Build query based on filters
            query = """
                SELECT a.date, a.time, s.subject_name, a.status
                FROM attendance a
                LEFT JOIN subjects s ON a.subject_id = s.subject_id
                WHERE a.student_id = %s
            """
            params = [self.user_id]
            
            # Add subject filter
            selected_subject = self.attendance_subject_var.get()
            if selected_subject and selected_subject != "All Subjects":
                subject_id = self.subject_dict.get(selected_subject)
                if subject_id:
                    query += " AND a.subject_id = %s"
                    params.append(subject_id)
            
            # Add date range filters
            from_date = self.from_date_var.get().strip()
            to_date = self.to_date_var.get().strip()
            
            if from_date:
                try:
                    datetime.strptime(from_date, '%Y-%m-%d')
                    query += " AND a.date >= %s"
                    params.append(from_date)
                except ValueError:
                    pass
                    
            if to_date:
                try:
                    datetime.strptime(to_date, '%Y-%m-%d')
                    query += " AND a.date <= %s"
                    params.append(to_date)
                except ValueError:
                    pass
            
            query += " ORDER BY a.date DESC, a.time DESC"
            
            cursor.execute(query, tuple(params))
            records = cursor.fetchall()
            
            # Calculate statistics
            total_classes = len(records)
            present_count = sum(1 for record in records if record['status'] == 'Present')
            absent_count = total_classes - present_count
            percentage = (present_count / total_classes * 100) if total_classes > 0 else 0
            
            # Update statistics labels
            self.total_classes_label.config(text=f"Total Classes: {total_classes}")
            self.present_label.config(text=f"Present: {present_count}")
            self.absent_label.config(text=f"Absent: {absent_count}")
            self.percentage_label.config(text=f"Percentage: {percentage:.1f}%")
            
            # Populate table
            for record in records:
                # Format date and time
                date_str = record['date'].strftime('%Y-%m-%d') if record['date'] else 'N/A'
                time_str = str(record['time']) if record['time'] else 'N/A'
                subject_name = record['subject_name'] or 'N/A'
                status = record['status'] or 'N/A'
                
                # Color code the status
                tags = ()
                if status == 'Present':
                    tags = ('present',)
                elif status == 'Absent':
                    tags = ('absent',)
                
                self.attendance_tree.insert("", tk.END, values=(
                    date_str, time_str, subject_name, status
                ), tags=tags)
            
            # Configure tag colors
            self.attendance_tree.tag_configure('present', foreground='green')
            self.attendance_tree.tag_configure('absent', foreground='red')
                
        except Exception as e:
            ErrorHandler.handle_error(e, "Attendance Loading Error")
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()
    
    def load_student_assignments(self, event=None):
        """Load assignments for the logged-in student"""
        if self.user_role != "student" or not self.user_id:
            return
            
        # Clear existing data
        for item in self.student_assignment_tree.get_children():
            self.student_assignment_tree.delete(item)
            
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            # Get student's division and subdivision
            cursor.execute(
                "SELECT division, subdivision FROM student WHERE id = %s", 
                (self.user_id,)
            )
            student_info = cursor.fetchone()
            
            if not student_info:
                messagebox.showerror("Error", "Student information not found")
                return
            
            # Build query for assignments
            query = """
                SELECT a.id, a.title, a.description, a.file_path, 
                       a.date_uploaded, a.due_date
                FROM assignments a
                WHERE (a.division = %s OR a.division = 'All Divisions')
                AND (a.subdivision = %s OR a.subdivision = 'All Subdivisions')
            """
            params = [student_info['division'], student_info['subdivision']]
            
            # Add subject filter
            selected_subject = self.student_assignment_subject_var.get()
            if selected_subject and selected_subject != "All Subjects":
                subject_id = self.subject_dict.get(selected_subject)
                if subject_id:
                    query += " AND a.subject_id = %s"
                    params.append(subject_id)
            
            query += " ORDER BY a.date_uploaded DESC"
            
            cursor.execute(query, tuple(params))
            assignments = cursor.fetchall()
            
            for assignment in assignments:
                upload_date = assignment['date_uploaded'].strftime('%d-%m-%Y') if assignment['date_uploaded'] else "N/A"
                due_date = assignment['due_date'].strftime('%d-%m-%Y') if assignment['due_date'] else "N/A"
                filename = os.path.basename(assignment['file_path']) if assignment['file_path'] else "No file"
                
                self.student_assignment_tree.insert("", tk.END, values=(
                    assignment['id'],
                    assignment['title'],
                    upload_date,
                    due_date,
                    assignment['description'],
                    filename
                ))
                
        except Exception as e:
            ErrorHandler.handle_error(e, "Assignment Loading Error")
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()
    
    def load_student_results(self, event=None):
        """Load results for the logged-in student"""
        if self.user_role != "student" or not self.user_id:
            return
            
        # Clear existing data
        for item in self.student_result_tree.get_children():
            self.student_result_tree.delete(item)
            
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            # Get student's division and subdivision
            cursor.execute(
                "SELECT division, subdivision FROM student WHERE id = %s", 
                (self.user_id,)
            )
            student_info = cursor.fetchone()
            
            if not student_info:
                messagebox.showerror("Error", "Student information not found")
                return
            
            # Build query for results
            query = """
                SELECT r.id, r.title, r.description, r.file_path, 
                       r.date_uploaded, r.exam_date
                FROM results r
                WHERE (r.division = %s OR r.division = 'All Divisions')
                AND (r.subdivision = %s OR r.subdivision = 'All Subdivisions')
            """
            params = [student_info['division'], student_info['subdivision']]
            
            # Add subject filter
            selected_subject = self.student_result_subject_var.get()
            if selected_subject and selected_subject != "All Subjects":
                subject_id = self.subject_dict.get(selected_subject)
                if subject_id:
                    query += " AND r.subject_id = %s"
                    params.append(subject_id)
            
            query += " ORDER BY r.date_uploaded DESC"
            
            cursor.execute(query, tuple(params))
            results = cursor.fetchall()
            
            for result in results:
                upload_date = result['date_uploaded'].strftime('%d-%m-%Y') if result['date_uploaded'] else "N/A"
                exam_date = result['exam_date'].strftime('%d-%m-%Y') if result['exam_date'] else "N/A"
                filename = os.path.basename(result['file_path']) if result['file_path'] else "No file"
                
                self.student_result_tree.insert("", tk.END, values=(
                    result['id'],
                    result['title'],
                    upload_date,
                    exam_date,
                    result['description'],
                    filename
                ))
                
        except Exception as e:
            ErrorHandler.handle_error(e, "Result Loading Error")
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()
    
    def download_student_assignment(self, event):
        """Download selected assignment file for student"""
        selected = self.student_assignment_tree.selection()
        if not selected:
            return
            
        item = self.student_assignment_tree.item(selected)
        assignment_id = item['values'][0]
        
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            cursor.execute("SELECT file_path, title FROM assignments WHERE id = %s", (assignment_id,))
            result = cursor.fetchone()
            
            if result and result['file_path'] and os.path.exists(result['file_path']):
                file_path = result['file_path']
                file_name = os.path.basename(file_path)
                
                save_path = filedialog.asksaveasfilename(
                    initialfile=file_name,
                    defaultextension=os.path.splitext(file_name)[1],
                    filetypes=(("All files", "*.*"),)
                )
                
                if save_path:
                    shutil.copy2(file_path, save_path)
                    UIUtils.show_info_message("Success", f"File saved to {save_path}")
            else:
                UIUtils.show_error_message("Error", "No file available for this assignment")
            
        except Exception as e:
            ErrorHandler.handle_error(e, "Download Error")
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()
    
    def download_student_result(self, event):
        """Download selected result file for student"""
        selected = self.student_result_tree.selection()
        if not selected:
            return
            
        item = self.student_result_tree.item(selected)
        result_id = item['values'][0]
        
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            cursor.execute("SELECT file_path, title FROM results WHERE id = %s", (result_id,))
            result = cursor.fetchone()
            
            if result and result['file_path'] and os.path.exists(result['file_path']):
                file_path = result['file_path']
                file_name = os.path.basename(file_path)
                
                save_path = filedialog.asksaveasfilename(
                    initialfile=file_name,
                    defaultextension=os.path.splitext(file_name)[1],
                    filetypes=(("All files", "*.*"),)
                )
                
                if save_path:
                    shutil.copy2(file_path, save_path)
                    UIUtils.show_info_message("Success", f"File saved to {save_path}")
            else:
                UIUtils.show_error_message("Error", "No file available for this result")
            
        except Exception as e:
            ErrorHandler.handle_error(e, "Download Error")
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()

if __name__ == "__main__":
    root = tk.Tk()
    app = StudentPortal(root, user_role="teacher", user_id=1)
    root.mainloop()
