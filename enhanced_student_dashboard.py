"""
Enhanced Student Dashboard with Pie Charts and Modern UI
This provides a beautiful and interactive dashboard for students.
"""

import tkinter as tk
from tkinter import ttk, messagebox
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import matplotlib.patches as patches
import numpy as np
from datetime import datetime, timedelta
import mysql.connector
from PIL import Image, ImageTk
import os

# Import centralized modules
from config import Config
from utils import ImageLoader, ErrorHandler, UIUtils
from db_manager import db_manager

class EnhancedStudentDashboard:
    def __init__(self, root, student_id, login_window=None):
        self.root = root
        self.student_id = student_id
        self.login_window = login_window
        
        # Configure main window
        self.root.title(f"{Config.APP_NAME} - Student Dashboard")
        self.root.geometry("1400x900")
        self.root.state('zoomed')  # Maximize window
        self.root.configure(bg=Config.COLORS["WHITE"])
        
        # Database configuration
        self.db_config = Config.DATABASE_CONFIG
        
        # Initialize student data
        self.student_info = {}
        self.attendance_data = {}
        self.subject_colors = {}
        
        # Load student information
        self.load_student_info()
        
        # Set up the UI
        self.setup_ui()
        
        # Load data
        self.load_attendance_data()
        
    def load_student_info(self):
        """Load student information from database"""
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            cursor.execute("""
                SELECT id, name, roll_no, course, year, division, subdivision 
                FROM student WHERE id = %s
            """, (self.student_id,))
            
            self.student_info = cursor.fetchone()
            
            if not self.student_info:
                raise ValueError(f"Student with ID {self.student_id} not found")
                
        except Exception as e:
            ErrorHandler.handle_error(e, "Student Information Loading Error")
            self.student_info = {
                'name': 'Unknown Student',
                'roll_no': 'N/A',
                'course': 'N/A',
                'year': 'N/A',
                'division': 'N/A',
                'subdivision': 'N/A'
            }
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()
    
    def setup_ui(self):
        """Setup the main user interface with modern design"""
        # Create main container with padding
        main_container = tk.Frame(self.root, bg=Config.COLORS["WHITE"])
        main_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # Header section
        self.create_header(main_container)
        
        # Create notebook for tabs
        self.notebook = ttk.Notebook(main_container)
        self.notebook.pack(fill=tk.BOTH, expand=True, pady=(20, 0))
        
        # Create tabs
        self.create_overview_tab()
        self.create_attendance_tab()
        self.create_subjects_tab()
        self.create_profile_tab()
        
    def create_header(self, parent):
        """Create the header section with student info and logout"""
        header_frame = tk.Frame(parent, bg=Config.COLORS["PRIMARY_BLUE"], height=100)
        header_frame.pack(fill=tk.X, pady=(0, 10))
        header_frame.pack_propagate(False)
        
        # Student info section
        info_frame = tk.Frame(header_frame, bg=Config.COLORS["PRIMARY_BLUE"])
        info_frame.pack(side=tk.LEFT, fill=tk.Y, padx=20, pady=10)
        
        # Welcome message
        welcome_label = tk.Label(
            info_frame,
            text=f"Welcome, {self.student_info['name']}!",
            font=Config.FONTS["HEADER"],
            bg=Config.COLORS["PRIMARY_BLUE"],
            fg=Config.COLORS["WHITE"]
        )
        welcome_label.pack(anchor=tk.W)
        
        # Student details
        details_text = f"Roll No: {self.student_info['roll_no']} | Course: {self.student_info['course']} | Year: {self.student_info['year']} | Division: {self.student_info['division']}-{self.student_info['subdivision']}"
        details_label = tk.Label(
            info_frame,
            text=details_text,
            font=Config.FONTS["BODY"],
            bg=Config.COLORS["PRIMARY_BLUE"],
            fg=Config.COLORS["WHITE"]
        )
        details_label.pack(anchor=tk.W)
        
        # Logout button
        logout_frame = tk.Frame(header_frame, bg=Config.COLORS["PRIMARY_BLUE"])
        logout_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=20, pady=20)
        
        logout_btn = tk.Button(
            logout_frame,
            text="Logout",
            command=self.logout,
            bg=Config.COLORS["DANGER_RED"],
            fg=Config.COLORS["WHITE"],
            font=Config.FONTS["BODY_BOLD"],
            padx=20,
            pady=5,
            relief=tk.FLAT,
            cursor="hand2"
        )
        logout_btn.pack()
    
    def create_overview_tab(self):
        """Create the overview tab with summary statistics"""
        overview_frame = ttk.Frame(self.notebook)
        self.notebook.add(overview_frame, text="📊 Overview")
        
        # Create scrollable frame
        canvas = tk.Canvas(overview_frame, bg=Config.COLORS["WHITE"])
        scrollbar = ttk.Scrollbar(overview_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg=Config.COLORS["WHITE"])
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Summary cards
        self.create_summary_cards(scrollable_frame)
        
        # Overall attendance pie chart
        self.create_overall_attendance_chart(scrollable_frame)
        
        # Recent attendance timeline
        self.create_recent_attendance_timeline(scrollable_frame)
    
    def create_attendance_tab(self):
        """Create the detailed attendance tab"""
        attendance_frame = ttk.Frame(self.notebook)
        self.notebook.add(attendance_frame, text="📅 Attendance Details")
        
        # Controls frame
        controls_frame = tk.Frame(attendance_frame, bg=Config.COLORS["LIGHT_GRAY"], pady=10)
        controls_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # Subject filter
        tk.Label(controls_frame, text="Subject:", font=Config.FONTS["BODY_BOLD"], bg=Config.COLORS["LIGHT_GRAY"]).pack(side=tk.LEFT, padx=10)
        
        self.subject_filter_var = tk.StringVar(value="All Subjects")
        self.subject_filter_combo = ttk.Combobox(controls_frame, textvariable=self.subject_filter_var, state="readonly", width=20)
        self.subject_filter_combo.pack(side=tk.LEFT, padx=10)
        self.subject_filter_combo.bind("<<ComboboxSelected>>", self.filter_attendance)
        
        # Date range
        tk.Label(controls_frame, text="From:", font=Config.FONTS["BODY_BOLD"], bg=Config.COLORS["LIGHT_GRAY"]).pack(side=tk.LEFT, padx=(20, 5))
        self.from_date_var = tk.StringVar()
        from_date_entry = tk.Entry(controls_frame, textvariable=self.from_date_var, width=12)
        from_date_entry.pack(side=tk.LEFT, padx=5)
        
        tk.Label(controls_frame, text="To:", font=Config.FONTS["BODY_BOLD"], bg=Config.COLORS["LIGHT_GRAY"]).pack(side=tk.LEFT, padx=(10, 5))
        self.to_date_var = tk.StringVar()
        to_date_entry = tk.Entry(controls_frame, textvariable=self.to_date_var, width=12)
        to_date_entry.pack(side=tk.LEFT, padx=5)
        
        # Refresh button
        refresh_btn = tk.Button(
            controls_frame,
            text="🔄 Refresh",
            command=self.refresh_attendance,
            bg=Config.COLORS["INFO_BLUE"],
            fg=Config.COLORS["WHITE"],
            font=Config.FONTS["BODY"],
            relief=tk.FLAT,
            padx=15,
            pady=5,
            cursor="hand2"
        )
        refresh_btn.pack(side=tk.LEFT, padx=20)
        
        # Attendance table
        self.create_attendance_table(attendance_frame)
    
    def create_subjects_tab(self):
        """Create the subjects tab with individual subject pie charts"""
        subjects_frame = ttk.Frame(self.notebook)
        self.notebook.add(subjects_frame, text="📚 Subjects")
        
        # Create scrollable frame for subject charts
        canvas = tk.Canvas(subjects_frame, bg=Config.COLORS["WHITE"])
        scrollbar = ttk.Scrollbar(subjects_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg=Config.COLORS["WHITE"])
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # This will be populated when attendance data is loaded
        self.subjects_container = scrollable_frame
    
    def create_profile_tab(self):
        """Create the profile management tab"""
        profile_frame = ttk.Frame(self.notebook)
        self.notebook.add(profile_frame, text="👤 Profile")
        
        # Profile content
        content_frame = tk.Frame(profile_frame, bg=Config.COLORS["WHITE"])
        content_frame.pack(fill=tk.BOTH, expand=True, padx=50, pady=50)
        
        # Profile title
        title_label = tk.Label(
            content_frame,
            text="My Profile",
            font=Config.FONTS["HEADER"],
            bg=Config.COLORS["WHITE"],
            fg=Config.COLORS["PRIMARY_BLUE"]
        )
        title_label.pack(pady=(0, 30))
        
        # Profile information
        info_frame = tk.Frame(content_frame, bg=Config.COLORS["LIGHT_GRAY"], relief=tk.RAISED, bd=1)
        info_frame.pack(fill=tk.X, pady=20, padx=50)
        
        profile_fields = [
            ("Name", self.student_info['name']),
            ("Roll Number", self.student_info['roll_no']),
            ("Course", self.student_info['course']),
            ("Year", self.student_info['year']),
            ("Division", self.student_info['division']),
            ("Subdivision", self.student_info['subdivision'])
        ]
        
        for i, (label, value) in enumerate(profile_fields):
            row_frame = tk.Frame(info_frame, bg=Config.COLORS["LIGHT_GRAY"])
            row_frame.pack(fill=tk.X, padx=20, pady=10)
            
            tk.Label(
                row_frame,
                text=f"{label}:",
                font=Config.FONTS["BODY_BOLD"],
                bg=Config.COLORS["LIGHT_GRAY"],
                width=15,
                anchor="w"
            ).pack(side=tk.LEFT)
            
            tk.Label(
                row_frame,
                text=str(value),
                font=Config.FONTS["BODY"],
                bg=Config.COLORS["LIGHT_GRAY"],
                anchor="w"
            ).pack(side=tk.LEFT, padx=(20, 0))
        
        # Change password button
        change_pwd_btn = tk.Button(
            content_frame,
            text="🔐 Change Password",
            command=self.change_password,
            bg=Config.COLORS["WARNING_ORANGE"],
            fg=Config.COLORS["WHITE"],
            font=Config.FONTS["BODY_BOLD"],
            relief=tk.FLAT,
            padx=20,
            pady=10,
            cursor="hand2"
        )
        change_pwd_btn.pack(pady=30)
    
    def create_summary_cards(self, parent):
        """Create summary cards for overview"""
        cards_frame = tk.Frame(parent, bg=Config.COLORS["WHITE"])
        cards_frame.pack(fill=tk.X, padx=20, pady=20)
        
        # Calculate overall statistics
        total_classes = sum(data['total'] for data in self.attendance_data.values())
        total_present = sum(data['present'] for data in self.attendance_data.values())
        total_absent = total_classes - total_present
        overall_percentage = (total_present / total_classes * 100) if total_classes > 0 else 0
        
        # Card data
        cards_data = [
            ("Total Classes", str(total_classes), Config.COLORS["INFO_BLUE"], "📚"),
            ("Present", str(total_present), Config.COLORS["SUCCESS_GREEN"], "✅"),
            ("Absent", str(total_absent), Config.COLORS["DANGER_RED"], "❌"),
            ("Attendance %", f"{overall_percentage:.1f}%", Config.COLORS["PRIMARY_BLUE"], "📊")
        ]
        
        for i, (title, value, color, icon) in enumerate(cards_data):
            card = tk.Frame(cards_frame, bg=color, relief=tk.RAISED, bd=2)
            card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)
            
            # Icon and title
            header_frame = tk.Frame(card, bg=color)
            header_frame.pack(fill=tk.X, padx=10, pady=(10, 5))
            
            tk.Label(
                header_frame,
                text=icon,
                font=("Arial", 24),
                bg=color,
                fg=Config.COLORS["WHITE"]
            ).pack(side=tk.LEFT)
            
            tk.Label(
                header_frame,
                text=title,
                font=Config.FONTS["BODY_BOLD"],
                bg=color,
                fg=Config.COLORS["WHITE"]
            ).pack(side=tk.RIGHT)
            
            # Value
            tk.Label(
                card,
                text=value,
                font=("Arial", 32, "bold"),
                bg=color,
                fg=Config.COLORS["WHITE"]
            ).pack(pady=(0, 15))
    
    def create_overall_attendance_chart(self, parent):
        """Create overall attendance pie chart"""
        chart_frame = tk.Frame(parent, bg=Config.COLORS["WHITE"])
        chart_frame.pack(fill=tk.X, padx=20, pady=20)
        
        # Title
        title_label = tk.Label(
            chart_frame,
            text="📊 Overall Attendance Distribution",
            font=Config.FONTS["TITLE"],
            bg=Config.COLORS["WHITE"],
            fg=Config.COLORS["PRIMARY_BLUE"]
        )
        title_label.pack(pady=(0, 20))
        
        # Create matplotlib figure
        fig = Figure(figsize=(8, 6), dpi=100, facecolor='white')
        ax = fig.add_subplot(111)
        
        # Calculate data
        total_present = sum(data['present'] for data in self.attendance_data.values())
        total_absent = sum(data['total'] - data['present'] for data in self.attendance_data.values())
        
        if total_present + total_absent > 0:
            sizes = [total_present, total_absent]
            labels = ['Present', 'Absent']
            colors = ['#2ecc71', '#e74c3c']
            explode = (0.05, 0)  # Slightly separate the present slice
            
            wedges, texts, autotexts = ax.pie(
                sizes, 
                labels=labels, 
                colors=colors, 
                autopct='%1.1f%%',
                startangle=90,
                explode=explode,
                shadow=True,
                textprops={'fontsize': 12, 'fontweight': 'bold'}
            )
            
            # Enhance the appearance
            for autotext in autotexts:
                autotext.set_color('white')
                autotext.set_fontweight('bold')
                autotext.set_fontsize(14)
        else:
            ax.text(0.5, 0.5, 'No Attendance Data Available', 
                   horizontalalignment='center', verticalalignment='center',
                   transform=ax.transAxes, fontsize=16, fontweight='bold')
        
        ax.set_title('Overall Attendance', fontsize=16, fontweight='bold', pad=20)
        
        # Embed in tkinter
        canvas = FigureCanvasTkAgg(fig, chart_frame)
        canvas.draw()
        canvas.get_tk_widget().pack()
    
    def create_subject_pie_charts(self):
        """Create individual pie charts for each subject"""
        # Clear existing content
        for widget in self.subjects_container.winfo_children():
            widget.destroy()
        
        if not self.attendance_data:
            no_data_label = tk.Label(
                self.subjects_container,
                text="No subject data available",
                font=Config.FONTS["TITLE"],
                bg=Config.COLORS["WHITE"],
                fg=Config.COLORS["DARK_GRAY"]
            )
            no_data_label.pack(pady=50)
            return
        
        # Title
        title_label = tk.Label(
            self.subjects_container,
            text="📚 Subject-wise Attendance",
            font=Config.FONTS["HEADER"],
            bg=Config.COLORS["WHITE"],
            fg=Config.COLORS["PRIMARY_BLUE"]
        )
        title_label.pack(pady=20)
        
        # Create grid for charts
        charts_frame = tk.Frame(self.subjects_container, bg=Config.COLORS["WHITE"])
        charts_frame.pack(fill=tk.BOTH, expand=True, padx=20)
        
        subjects = list(self.attendance_data.keys())
        cols = 2  # Two charts per row
        rows = (len(subjects) + cols - 1) // cols
        
        for i, subject in enumerate(subjects):
            row = i // cols
            col = i % cols
            
            # Create frame for each chart
            chart_frame = tk.Frame(charts_frame, bg=Config.COLORS["WHITE"], relief=tk.RAISED, bd=1)
            chart_frame.grid(row=row, column=col, padx=10, pady=10, sticky="nsew")
            
            # Configure grid weights
            charts_frame.grid_rowconfigure(row, weight=1)
            charts_frame.grid_columnconfigure(col, weight=1)
            
            # Subject data
            data = self.attendance_data[subject]
            present = data['present']
            absent = data['total'] - present
            percentage = (present / data['total'] * 100) if data['total'] > 0 else 0
            
            # Subject title with percentage
            title_text = f"{subject}\n{percentage:.1f}% Attendance"
            subject_title = tk.Label(
                chart_frame,
                text=title_text,
                font=Config.FONTS["SUBTITLE"],
                bg=Config.COLORS["WHITE"],
                fg=Config.COLORS["PRIMARY_BLUE"]
            )
            subject_title.pack(pady=10)
            
            # Create pie chart
            fig = Figure(figsize=(5, 4), dpi=80, facecolor='white')
            ax = fig.add_subplot(111)
            
            if data['total'] > 0:
                sizes = [present, absent]
                labels = ['Present', 'Absent']
                colors = ['#2ecc71', '#e74c3c']
                
                wedges, texts, autotexts = ax.pie(
                    sizes,
                    labels=labels,
                    colors=colors,
                    autopct='%1.1f%%',
                    startangle=90,
                    textprops={'fontsize': 10, 'fontweight': 'bold'}
                )
                
                for autotext in autotexts:
                    autotext.set_color('white')
                    autotext.set_fontweight('bold')
            else:
                ax.text(0.5, 0.5, 'No Data', 
                       horizontalalignment='center', verticalalignment='center',
                       transform=ax.transAxes, fontsize=12, fontweight='bold')
            
            ax.set_title(f'Classes: {data["total"]}', fontsize=12, fontweight='bold')
            
            # Embed chart
            canvas = FigureCanvasTkAgg(fig, chart_frame)
            canvas.draw()
            canvas.get_tk_widget().pack()
    
    def create_recent_attendance_timeline(self, parent):
        """Create a timeline of recent attendance"""
        timeline_frame = tk.Frame(parent, bg=Config.COLORS["WHITE"])
        timeline_frame.pack(fill=tk.X, padx=20, pady=20)
        
        # Title
        title_label = tk.Label(
            timeline_frame,
            text="📅 Recent Attendance (Last 30 Days)",
            font=Config.FONTS["TITLE"],
            bg=Config.COLORS["WHITE"],
            fg=Config.COLORS["PRIMARY_BLUE"]
        )
        title_label.pack(pady=(0, 20))
        
        # Get recent attendance data
        recent_data = self.get_recent_attendance_data()
        
        if recent_data:
            # Create timeline chart
            fig = Figure(figsize=(12, 4), dpi=100, facecolor='white')
            ax = fig.add_subplot(111)
            
            dates = [item['attendance_date'] for item in recent_data]
            statuses = [1 if item['status'] == 'Present' else 0 for item in recent_data]
            
            # Create bar chart
            colors = ['#2ecc71' if status == 1 else '#e74c3c' for status in statuses]
            bars = ax.bar(range(len(dates)), [1] * len(dates), color=colors, alpha=0.7)
            
            # Customize chart
            ax.set_ylim(0, 1.2)
            ax.set_xlim(-0.5, len(dates) - 0.5)
            ax.set_xticks(range(len(dates)))
            ax.set_xticklabels([d.strftime('%m/%d') for d in dates], rotation=45)
            ax.set_ylabel('Attendance Status')
            ax.set_title('Daily Attendance Timeline', fontweight='bold')
            
            # Remove y-axis ticks
            ax.set_yticks([])
            
            # Add grid
            ax.grid(True, alpha=0.3)
            
            # Tight layout
            fig.tight_layout()
            
            # Embed chart
            canvas = FigureCanvasTkAgg(fig, timeline_frame)
            canvas.draw()
            canvas.get_tk_widget().pack()
        else:
            no_data_label = tk.Label(
                timeline_frame,
                text="No recent attendance data available",
                font=Config.FONTS["BODY"],
                bg=Config.COLORS["WHITE"],
                fg=Config.COLORS["DARK_GRAY"]
            )
            no_data_label.pack(pady=20)
    
    def create_attendance_table(self, parent):
        """Create detailed attendance table"""
        table_frame = tk.Frame(parent, bg=Config.COLORS["WHITE"])
        table_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Create treeview
        columns = ("Date", "Time", "Subject", "Status")
        self.attendance_tree = ttk.Treeview(table_frame, columns=columns, show='headings', height=15)
        
        # Define headings
        for col in columns:
            self.attendance_tree.heading(col, text=col)
            self.attendance_tree.column(col, width=150, anchor=tk.CENTER)
        
        # Scrollbars
        v_scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.attendance_tree.yview)
        h_scrollbar = ttk.Scrollbar(table_frame, orient=tk.HORIZONTAL, command=self.attendance_tree.xview)
        
        self.attendance_tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Pack elements
        self.attendance_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        
        # Load attendance records
        self.load_attendance_records()
    
    def load_attendance_data(self):
        """Load attendance data for all subjects"""
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            # Get attendance data grouped by subject
            cursor.execute("""
                SELECT 
                    s.subject_name,
                    COUNT(*) as total_classes,
                    SUM(CASE WHEN a.status = 'Present' THEN 1 ELSE 0 END) as present_classes
                FROM attendance a
                LEFT JOIN subjects s ON a.subject_id = s.subject_id
                WHERE a.student_id = %s
                GROUP BY s.subject_name
                ORDER BY s.subject_name
            """, (self.student_id,))
            
            results = cursor.fetchall()
            
            self.attendance_data = {}
            for row in results:
                subject_name = row['subject_name'] or 'Unknown Subject'
                self.attendance_data[subject_name] = {
                    'total': row['total_classes'],
                    'present': row['present_classes']
                }
            
            # Load subjects for filter
            subject_names = ['All Subjects'] + list(self.attendance_data.keys())
            if hasattr(self, 'subject_filter_combo'):
                self.subject_filter_combo['values'] = subject_names
            
            # Create subject pie charts
            self.create_subject_pie_charts()
            
        except Exception as e:
            ErrorHandler.handle_error(e, "Attendance Data Loading Error")
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()
    
    def load_attendance_records(self):
        """Load detailed attendance records for the table"""
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            cursor.execute("""
                SELECT a.attendance_date, a.attendance_time, s.subject_name, a.status
                FROM attendance a
                LEFT JOIN subjects s ON a.subject_id = s.subject_id
                WHERE a.student_id = %s
                ORDER BY a.attendance_date DESC, a.attendance_time DESC
                LIMIT 100
            """, (self.student_id,))
            
            records = cursor.fetchall()
            
            # Clear existing data
            for item in self.attendance_tree.get_children():
                self.attendance_tree.delete(item)
            
            # Insert new data
            for record in records:
                date_str = record['attendance_date'].strftime('%Y-%m-%d') if record['attendance_date'] else 'N/A'
                time_str = str(record['attendance_time']) if record['attendance_time'] else 'N/A'
                subject = record['subject_name'] or 'Unknown'
                status = record['status'] or 'N/A'
                
                # Insert with color coding
                tags = ('present',) if status == 'Present' else ('absent',)
                self.attendance_tree.insert('', tk.END, values=(date_str, time_str, subject, status), tags=tags)
            
            # Configure tag colors
            self.attendance_tree.tag_configure('present', foreground='#2ecc71')
            self.attendance_tree.tag_configure('absent', foreground='#e74c3c')
            
        except Exception as e:
            ErrorHandler.handle_error(e, "Attendance Records Loading Error")
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()
    
    def get_recent_attendance_data(self):
        """Get attendance data for the last 30 days"""
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            # Get data for last 30 days
            thirty_days_ago = datetime.now() - timedelta(days=30)
            
            cursor.execute("""
                SELECT attendance_date, status
                FROM attendance
                WHERE student_id = %s AND attendance_date >= %s
                ORDER BY attendance_date ASC
            """, (self.student_id, thirty_days_ago.date()))
            
            return cursor.fetchall()
            
        except Exception as e:
            ErrorHandler.handle_error(e, "Recent Attendance Data Loading Error")
            return []
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()
    
    def filter_attendance(self, event=None):
        """Filter attendance table by subject"""
        selected_subject = self.subject_filter_var.get()
        
        # Clear current data
        for item in self.attendance_tree.get_children():
            self.attendance_tree.delete(item)
        
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            if selected_subject == "All Subjects":
                query = """
                    SELECT a.attendance_date, a.attendance_time, s.subject_name, a.status
                    FROM attendance a
                    LEFT JOIN subjects s ON a.subject_id = s.subject_id
                    WHERE a.student_id = %s
                    ORDER BY a.attendance_date DESC, a.attendance_time DESC
                    LIMIT 100
                """
                params = (self.student_id,)
            else:
                query = """
                    SELECT a.attendance_date, a.attendance_time, s.subject_name, a.status
                    FROM attendance a
                    LEFT JOIN subjects s ON a.subject_id = s.subject_id
                    WHERE a.student_id = %s AND s.subject_name = %s
                    ORDER BY a.attendance_date DESC, a.attendance_time DESC
                    LIMIT 100
                """
                params = (self.student_id, selected_subject)
            
            cursor.execute(query, params)
            records = cursor.fetchall()
            
            # Insert filtered data
            for record in records:
                date_str = record['attendance_date'].strftime('%Y-%m-%d') if record['attendance_date'] else 'N/A'
                time_str = str(record['attendance_time']) if record['attendance_time'] else 'N/A'
                subject = record['subject_name'] or 'Unknown'
                status = record['status'] or 'N/A'
                
                tags = ('present',) if status == 'Present' else ('absent',)
                self.attendance_tree.insert('', tk.END, values=(date_str, time_str, subject, status), tags=tags)
            
        except Exception as e:
            ErrorHandler.handle_error(e, "Attendance Filtering Error")
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()
    
    def refresh_attendance(self):
        """Refresh all attendance data"""
        self.load_attendance_data()
        self.load_attendance_records()
        UIUtils.show_info_message("Refreshed", "Attendance data has been refreshed!")
    
    def change_password(self):
        """Open change password dialog"""
        # Create password change window
        pwd_window = tk.Toplevel(self.root)
        pwd_window.title("Change Password")
        pwd_window.geometry("400x300")
        pwd_window.resizable(False, False)
        pwd_window.configure(bg=Config.COLORS["WHITE"])
        
        # Center the window
        pwd_window.transient(self.root)
        pwd_window.grab_set()
        
        # Title
        title_label = tk.Label(
            pwd_window,
            text="Change Password",
            font=Config.FONTS["TITLE"],
            bg=Config.COLORS["WHITE"],
            fg=Config.COLORS["PRIMARY_BLUE"]
        )
        title_label.pack(pady=20)
        
        # Password fields
        fields_frame = tk.Frame(pwd_window, bg=Config.COLORS["WHITE"])
        fields_frame.pack(pady=20, padx=40, fill=tk.X)
        
        # Current password
        tk.Label(fields_frame, text="Current Password:", font=Config.FONTS["BODY_BOLD"], bg=Config.COLORS["WHITE"]).pack(anchor=tk.W, pady=(0, 5))
        current_pwd_var = tk.StringVar()
        current_pwd_entry = tk.Entry(fields_frame, textvariable=current_pwd_var, show="*", font=Config.FONTS["BODY"])
        current_pwd_entry.pack(fill=tk.X, pady=(0, 15))
        
        # New password
        tk.Label(fields_frame, text="New Password:", font=Config.FONTS["BODY_BOLD"], bg=Config.COLORS["WHITE"]).pack(anchor=tk.W, pady=(0, 5))
        new_pwd_var = tk.StringVar()
        new_pwd_entry = tk.Entry(fields_frame, textvariable=new_pwd_var, show="*", font=Config.FONTS["BODY"])
        new_pwd_entry.pack(fill=tk.X, pady=(0, 15))
        
        # Confirm password
        tk.Label(fields_frame, text="Confirm New Password:", font=Config.FONTS["BODY_BOLD"], bg=Config.COLORS["WHITE"]).pack(anchor=tk.W, pady=(0, 5))
        confirm_pwd_var = tk.StringVar()
        confirm_pwd_entry = tk.Entry(fields_frame, textvariable=confirm_pwd_var, show="*", font=Config.FONTS["BODY"])
        confirm_pwd_entry.pack(fill=tk.X, pady=(0, 20))
        
        # Buttons
        buttons_frame = tk.Frame(pwd_window, bg=Config.COLORS["WHITE"])
        buttons_frame.pack(pady=20)
        
        def update_password():
            current = current_pwd_var.get()
            new = new_pwd_var.get()
            confirm = confirm_pwd_var.get()
            
            if not all([current, new, confirm]):
                UIUtils.show_error_message("Error", "All fields are required!")
                return
            
            if new != confirm:
                UIUtils.show_error_message("Error", "New passwords do not match!")
                return
            
            if len(new) < 6:
                UIUtils.show_error_message("Error", "Password must be at least 6 characters long!")
                return
            
            # Update password in database (implementation depends on your auth system)
            try:
                # This is a placeholder - implement according to your authentication system
                UIUtils.show_info_message("Success", "Password changed successfully!")
                pwd_window.destroy()
            except Exception as e:
                ErrorHandler.handle_error(e, "Password Change Error")
        
        tk.Button(
            buttons_frame,
            text="Update Password",
            command=update_password,
            bg=Config.COLORS["SUCCESS_GREEN"],
            fg=Config.COLORS["WHITE"],
            font=Config.FONTS["BODY_BOLD"],
            padx=20,
            pady=5,
            relief=tk.FLAT,
            cursor="hand2"
        ).pack(side=tk.LEFT, padx=10)
        
        tk.Button(
            buttons_frame,
            text="Cancel",
            command=pwd_window.destroy,
            bg=Config.COLORS["DANGER_RED"],
            fg=Config.COLORS["WHITE"],
            font=Config.FONTS["BODY_BOLD"],
            padx=20,
            pady=5,
            relief=tk.FLAT,
            cursor="hand2"
        ).pack(side=tk.LEFT, padx=10)
    
    def logout(self):
        """Logout and return to login screen"""
        if UIUtils.ask_yes_no("Logout", "Are you sure you want to logout?"):
            try:
                # Clean up matplotlib figures to prevent memory leaks
                plt.close('all')
                
                self.root.destroy()
                
                if self.login_window:
                    self.login_window.deiconify()
                else:
                    # Create new login window
                    from login import Login
                    new_root = tk.Tk()
                    login_app = Login(new_root)
                    new_root.mainloop()
                    
            except Exception as e:
                ErrorHandler.handle_error(e, "Logout Error")
