import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import mysql.connector
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import os
from PIL import Image, ImageTk
import io
from datetime import datetime
import traceback
import sys
import random
import string
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import shutil

class StudentDashboard:
    def __init__(self, root, student_id):
        self.root = root
        self.student_id = student_id
        self.root.title("Student Dashboard")
        self.root.state('zoomed')  # Maximize window
        self.root.configure(bg="white")
        
        # Database configuration
        self.db_config = {
            "host": "localhost",
            "user": "root",
            "password": "Sahil@2004",
            "database": "face_recognizer"
        }
        
        print(f"Loaded student with ID: {self.student_id}")
        
        # Section visibility flags
        self.sections = {
            "attendance": True,
            "assignments": False,
            "results": False
        }
        
        # Initialize subject IDs dictionary
        self.subject_ids = {}
        
        # Load student data
        self.student_data = self.get_student_data()
        
        if self.student_data:
            print(f"Loaded student info: {self.student_data['name']}")
        else:
            print("Failed to load student data")
            messagebox.showerror("Error", "Failed to load student data")
            return
        
        # Image reference holder
        self.image_references = []
        
        # Verify database tables
        self.verify_tables()
        
        # Setup UI
        self.setup_ui()
    
    def verify_tables(self):
        """Check if required tables exist and create if needed"""
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor()
            
            # Create student_profiles table if doesn't exist
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS student_profiles (
                    id INT PRIMARY KEY AUTO_INCREMENT,
                    student_id INT NOT NULL UNIQUE,
                    email VARCHAR(255),
                    profile_image LONGBLOB,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    FOREIGN KEY (student_id) REFERENCES student(id) ON DELETE CASCADE
                )
            """)
            
            conn.commit()
            print("Database tables verified")
            
        except mysql.connector.Error as err:
            print(f"Error verifying tables: {err}")
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()
    
    def get_student_data(self):
        """Get student basic information"""
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            # Get student information
            cursor.execute("""
                SELECT s.*, d.division as div_name, d.subdivision as subdiv_name
                FROM student s
                LEFT JOIN divisions d ON s.division_id = d.id
                WHERE s.id = %s
            """, (self.student_id,))
            
            student = cursor.fetchone()
            return student
            
        except mysql.connector.Error as err:
            print(f"Error getting student data: {err}")
            return None
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()
    
    def setup_ui(self):
        """Set up the dashboard user interface"""
        # Main container
        main_container = tk.Frame(self.root, bg="white")
        main_container.pack(fill="both", expand=True)
        
        # Header with welcome message and student info
        self.create_header(main_container)
        
        # Main content area with sidebar and content frame
        content_container = tk.Frame(main_container, bg="white")
        content_container.pack(fill="both", expand=True)
        
        # Left sidebar for navigation
        self.create_sidebar(content_container)
        
        # Right content area for displaying data
        self.content_frame = tk.Frame(content_container, bg="white", bd=1, relief="groove")
        self.content_frame.pack(side="right", fill="both", expand=True, padx=10, pady=10)
        
        # Subject filter only (no year/division/subdivision)
        self.filter_frame = tk.Frame(self.content_frame, bg="white")
        self.filter_frame.pack(fill="x", pady=5)
        
        # Subject Filter
        tk.Label(self.filter_frame, text="Subject:", bg="white").pack(side="left", padx=5)
        self.subject_var = tk.StringVar(value="All Subjects")
        self.subject_dropdown = ttk.Combobox(self.filter_frame, textvariable=self.subject_var, state="readonly", width=25)
        self.subject_dropdown.pack(side="left", padx=5)
        
        # Apply button
        apply_btn = tk.Button(self.filter_frame, text="Apply Filter", command=self.apply_filter,
                             bg="#1e3d6b", fg="white", padx=10)
        apply_btn.pack(side="left", padx=10)
        
        # Load subject options and show attendance by default
        self.load_subject_options()
        self.show_attendance()
    
    def create_header(self, parent):
        """Create header with student information"""
        header_frame = tk.Frame(parent, bg="#1e3d6b", height=80)
        header_frame.pack(fill="x")
        
        # Student profile picture (placeholder)
        profile_img = self.load_profile_picture()
        if profile_img:
            profile_label = tk.Label(header_frame, image=profile_img, bg="#1e3d6b")
            profile_label.image = profile_img  # Keep reference
            profile_label.pack(side="left", padx=(20, 10), pady=10)
        
        # Student information
        info_frame = tk.Frame(header_frame, bg="#1e3d6b")
        info_frame.pack(side="left", padx=10, pady=10, anchor="w")
        
        welcome_text = f"Welcome, {self.student_data['name']}"
        tk.Label(info_frame, text=welcome_text, font=("Arial", 16, "bold"), 
               bg="#1e3d6b", fg="white").pack(anchor="w")
        
        division_name = f"{self.student_data.get('div_name', '')}-{self.student_data.get('subdiv_name', '')}"
        details_text = f"Roll No: {self.student_data['roll_no']} | Division: {division_name} | Year: {self.student_data.get('year', 'N/A')}"
        tk.Label(info_frame, text=details_text, font=("Arial", 12), 
               bg="#1e3d6b", fg="white").pack(anchor="w")
        
        # Date display on right
        date_text = datetime.now().strftime("%A, %d %B %Y")
        tk.Label(header_frame, text=date_text, font=("Arial", 12), 
               bg="#1e3d6b", fg="white").pack(side="right", padx=20, pady=10)
    
    def load_profile_picture(self):
        """Load student profile picture if exists, or use default"""
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            # Check if student_profiles table exists first
            cursor.execute("""
                SELECT COUNT(*) as count
                FROM information_schema.tables
                WHERE table_schema = %s AND table_name = 'student_profiles'
            """, (self.db_config['database'],))
            
            table_exists = cursor.fetchone()['count'] > 0
            
            if not table_exists:
                # Table doesn't exist yet, use a default image
                return self.create_profile_image_placeholder()
            
            # Check if student has a profile picture
            cursor.execute("""
                SELECT profile_image 
                FROM student_profiles 
                WHERE student_id = %s
            """, (self.student_id,))
            
            result = cursor.fetchone()
            
            if result and result['profile_image']:
                # Convert binary data to image
                image_data = result['profile_image']
                image = Image.open(io.BytesIO(image_data))
                image = image.resize((60, 60), Image.LANCZOS)
                photo_img = ImageTk.PhotoImage(image)
                self.image_references.append(photo_img)  # Keep reference
                return photo_img
            else:
                # Try to load default profile picture
                return self.create_profile_image_placeholder()
                
        except Exception as e:
            print(f"Error loading profile picture: {e}")
            return self.create_profile_image_placeholder()
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()
    
    def create_profile_image_placeholder(self):
        """Create a placeholder profile image"""
        try:
            # Create a simple blue square without text
            img = Image.new('RGB', (60, 60), color="#3498db")
            photo_img = ImageTk.PhotoImage(img)
            self.image_references.append(photo_img)  # Keep reference
            return photo_img
            
        except Exception as e:
            print(f"Error creating placeholder image: {e}")
            # Return a blank image if all else fails
            blank_img = Image.new('RGB', (60, 60), color="#3498db")
            photo_img = ImageTk.PhotoImage(blank_img)
            self.image_references.append(photo_img)
            return photo_img
    
    def create_sidebar(self, parent):
        """Create navigation sidebar"""
        self.sidebar = tk.Frame(parent, bg="#f0f0f0", width=200)
        self.sidebar.pack(side="left", fill="y", padx=10, pady=10)
        
        # Keep the width fixed
        self.sidebar.pack_propagate(False)
        
        # Navigation buttons
        attendance_btn = tk.Button(self.sidebar, text="Attendance", 
                                 command=self.show_attendance,
                                 bg="#1e3d6b", fg="white",
                                 font=("Arial", 12),
                                 width=20, pady=5)
        attendance_btn.pack(pady=10)
        
        assignments_btn = tk.Button(self.sidebar, text="Assignments", 
                                  command=self.show_assignments,
                                  bg="#1e3d6b", fg="white",
                                  font=("Arial", 12),
                                  width=20, pady=5)
        assignments_btn.pack(pady=10)
        
        results_btn = tk.Button(self.sidebar, text="Results", 
                              command=self.show_results,
                              bg="#1e3d6b", fg="white",
                              font=("Arial", 12),
                              width=20, pady=5)
        results_btn.pack(pady=10)
        
        # Profile manager button
        profile_btn = tk.Button(self.sidebar, text="Profile Manager", 
                              command=self.open_profile_manager,
                              bg="#1e3d6b", fg="white",
                              font=("Arial", 12),
                              width=20, pady=5)
        profile_btn.pack(pady=10)
        
        # Logout button
        logout_btn = tk.Button(self.sidebar, text="Logout", 
                             command=self.logout,
                             bg="#e74c3c", fg="white",
                             font=("Arial", 12),
                             width=20, pady=5)
        logout_btn.pack(side="bottom", pady=20)
    
    def load_subject_options(self):
        """Load subject options for the dropdown"""
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            # First check if subjects table exists
            cursor.execute("""
                SELECT COUNT(*) as count
                FROM information_schema.tables
                WHERE table_schema = %s AND table_name = 'subjects'
            """, (self.db_config['database'],))
            
            if cursor.fetchone()['count'] == 0:
                print("Subjects table does not exist")
                return
            
            # Get all subjects
            cursor.execute("""
                SELECT subject_name, subject_id
                FROM subjects
                ORDER BY subject_name
            """)
            
            subjects = cursor.fetchall()
            
            if not subjects:
                print("No subjects found in the database")
                return
            
            # Set dropdown values
            subject_names = ["All Subjects"] + [subject['subject_name'] for subject in subjects]
            self.subject_dropdown['values'] = subject_names
            
            # Store subject IDs for later use
            self.subject_ids = {subject['subject_name']: subject['subject_id'] for subject in subjects}
            
        except mysql.connector.Error as err:
            print(f"Error loading subject options: {err}")
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()
    
    def apply_filter(self):
        """Apply subject filter and refresh data"""
        # Refresh the current section
        if self.sections["attendance"]:
            self.show_attendance()
        elif self.sections["assignments"]:
            self.show_assignments()
        elif self.sections["results"]:
            self.show_results()
    
    def show_attendance(self):
        """Show attendance data and visualization"""
        # Reset section visibility
        self.sections = {k: False for k in self.sections}
        self.sections["attendance"] = True
        
        # Clear content frame
        for widget in self.content_frame.winfo_children():
            if widget != self.filter_frame:
                widget.destroy()
        
        # Show attendance visualization
        self.attendance_frame = tk.Frame(self.content_frame, bg="white")
        self.attendance_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Title
        title_label = tk.Label(self.attendance_frame, text="Attendance Overview", 
                             font=("Arial", 16, "bold"), bg="white")
        title_label.pack(pady=10)
        
        # Display attendance visualization
        self.visualize_attendance()
        
        # Show attendance details by subject
        self.show_attendance_by_subject()
    
    def visualize_attendance(self):
        """Create and display attendance visualization charts with both present and absent data"""
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            # Get selected subject
            subject_filter = self.subject_var.get()
            
            # First check if the attendance table exists
            cursor.execute("""
                SELECT COUNT(*) as count
                FROM information_schema.tables
                WHERE table_schema = %s AND table_name = 'attendance'
            """, (self.db_config['database'],))
            
            result = cursor.fetchone()
            
            if result['count'] == 0:
                # Table doesn't exist
                no_data_label = tk.Label(self.attendance_frame,
                                       text="No attendance data available yet (attendance table not found)",
                                       font=("Arial", 14),
                                       bg="white")
                no_data_label.pack(pady=20)
                return
            
            # Get total attendance records
            query_total = """
                SELECT COUNT(*) as total
                FROM attendance
                WHERE student_id = %s
            """
            params_total = [self.student_id]
            
            # Add subject filter if selected
            if subject_filter != "All Subjects" and subject_filter in self.subject_ids:
                query_total += " AND subject_id = %s"
                params_total.append(self.subject_ids[subject_filter])
            
            cursor.execute(query_total, tuple(params_total))
            total_result = cursor.fetchone()
            total_count = total_result['total'] if total_result else 0
            
            # Get present count (using exact case match 'Present')
            query_present = """
                SELECT COUNT(*) as present
                FROM attendance 
                WHERE student_id = %s AND status = 'Present'
            """
            params_present = [self.student_id]
            
            # Add subject filter if selected
            if subject_filter != "All Subjects" and subject_filter in self.subject_ids:
                query_present += " AND subject_id = %s"
                params_present.append(self.subject_ids[subject_filter])
            
            cursor.execute(query_present, tuple(params_present))
            present_result = cursor.fetchone()
            present_count = present_result['present'] if present_result else 0
            
            # Get absent count (using exact case match 'Absent')
            query_absent = """
                SELECT COUNT(*) as absent
                FROM attendance 
                WHERE student_id = %s AND status = 'Absent'
            """
            params_absent = [self.student_id]
            
            # Add subject filter if selected
            if subject_filter != "All Subjects" and subject_filter in self.subject_ids:
                query_absent += " AND subject_id = %s"
                params_absent.append(self.subject_ids[subject_filter])
            
            cursor.execute(query_absent, tuple(params_absent))
            absent_result = cursor.fetchone()
            absent_count = absent_result['absent'] if absent_result else 0
            
            # Sanity check - total should equal present + absent
            if total_count != (present_count + absent_count):
                print(f"Attendance count mismatch: total={total_count}, present={present_count}, absent={absent_count}")
                # Use the more accurate direct counts
                total_count = present_count + absent_count
            
            if total_count == 0:
                # No attendance data yet
                no_data_label = tk.Label(self.attendance_frame,
                                       text="No attendance data available yet",
                                       font=("Arial", 14),
                                       bg="white")
                no_data_label.pack(pady=20)
                return
            
            # Calculate percentages
            present_percent = (present_count / total_count) * 100 if total_count > 0 else 0
            absent_percent = (absent_count / total_count) * 100 if total_count > 0 else 0
            
            print(f"Attendance stats: Total={total_count}, Present={present_count}, Absent={absent_count}")
            
            # Create pie chart 
            fig, ax = plt.subplots(figsize=(6, 5))
            
            # Always include both values in the pie chart
            labels = ['Present', 'Absent']
            sizes = [present_count, absent_count]
            colors = ['#4CAF50', '#f44336']  # Green for present, red for absent
            explode = (0.05, 0.05)  # Slightly explode both segments
            
            # Create the pie chart with both segments guaranteed
            wedges, texts, autotexts = ax.pie(
                sizes, 
                labels=labels,
                explode=explode,
                colors=colors,
                autopct='%1.1f%%',
                startangle=90,
                shadow=True,
                wedgeprops={'edgecolor': 'white', 'linewidth': 1}
            )
            
            # Make text more visible
            for text in texts:
                text.set_fontsize(12)
                
            for autotext in autotexts:
                autotext.set_fontsize(12)
                autotext.set_fontweight('bold')
                autotext.set_color('white')
            
            ax.axis('equal')  # Equal aspect ratio ensures that pie is drawn as a circle
            
            # Set title based on filter
            if subject_filter != "All Subjects":
                ax.set_title(f'Attendance for {subject_filter}', fontsize=14, pad=10)
            else:
                ax.set_title('Overall Attendance', fontsize=14, pad=10)
            
            # Add a custom legend showing the actual attendance counts
            legend_text = [f'Present: {present_count} ({present_percent:.1f}%)', 
                          f'Absent: {absent_count} ({absent_percent:.1f}%)',
                          f'Total: {total_count}']
            
            ax.legend(legend_text, loc='upper center', bbox_to_anchor=(0.5, -0.05), 
                     shadow=True, fontsize=12)
            
            plt.tight_layout()
            
            # Embed plot in tkinter window
            canvas = FigureCanvasTkAgg(fig, master=self.attendance_frame)
            canvas.draw()
            canvas.get_tk_widget().pack(pady=10)
            
            # Save reference to prevent garbage collection
            self.image_references.append(canvas)
            
        except Exception as e:
            print(f"Error visualizing attendance: {e}")
            traceback.print_exc()
            # Display error message in the UI
            error_label = tk.Label(self.attendance_frame,
                                  text=f"Could not load attendance visualization: {str(e)}",
                                  font=("Arial", 12),
                                  fg="red",
                                  bg="white")
            error_label.pack(pady=10)
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()
    
    def show_attendance_by_subject(self):
        """Show attendance breakdown by subject"""
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            # Create frame for attendance details
            details_frame = tk.Frame(self.attendance_frame, bg="white")
            details_frame.pack(fill="both", expand=True, pady=10)
            
            # Title
            detail_title = tk.Label(details_frame, text="Attendance by Subject", 
                                  font=("Arial", 14, "bold"), bg="white")
            detail_title.pack(pady=10)
            
            # Create treeview for attendance data
            columns = ("subject", "present", "absent", "percentage")
            tree = ttk.Treeview(details_frame, columns=columns, show="headings", height=10)
            
            # Configure columns
            tree.heading("subject", text="Subject")
            tree.heading("present", text="Present")
            tree.heading("absent", text="Absent")
            tree.heading("percentage", text="Attendance %")
            
            tree.column("subject", width=200, anchor="w")
            tree.column("present", width=100, anchor="center")
            tree.column("absent", width=100, anchor="center")
            tree.column("percentage", width=100, anchor="center")
            
            # Add scrollbar
            scrollbar = ttk.Scrollbar(details_frame, orient="vertical", command=tree.yview)
            tree.configure(yscrollcommand=scrollbar.set)
            scrollbar.pack(side="right", fill="y")
            tree.pack(fill="both", expand=True)
            
            # Get subject filter
            subject_filter = self.subject_var.get()
            
            # Query to include all subjects with attendance data for this student
            query = """
                SELECT 
                    s.subject_name,
                    COUNT(CASE WHEN a.status = 'Present' THEN 1 END) as present_count,
                    COUNT(CASE WHEN a.status = 'Absent' THEN 1 END) as absent_count,
                    COUNT(*) as total_count
                FROM subjects s
                LEFT JOIN attendance a ON s.subject_id = a.subject_id AND a.student_id = %s
                GROUP BY s.subject_name
                ORDER BY s.subject_name
            """
            
            cursor.execute(query, (self.student_id,))
            subjects = cursor.fetchall()
            
            if not subjects:
                # No data available
                tree.insert("", "end", values=("No attendance data available", "", "", ""))
            else:
                # Add data rows
                for subject in subjects:
                    present = subject['present_count'] or 0
                    absent = subject['absent_count'] or 0
                    total = present + absent
                    
                    if total > 0:
                        percentage = f"{(present/total)*100:.1f}%"
                    else:
                        percentage = "N/A"
                    
                    # Only show filtered subject if filter is applied
                    if subject_filter == "All Subjects" or subject['subject_name'] == subject_filter:
                        tree.insert("", "end", values=(
                            subject['subject_name'],
                            present,
                            absent,
                            percentage
                        ))
            
        except mysql.connector.Error as err:
            print(f"Error in attendance by subject: {err}")
            error_label = tk.Label(details_frame if 'details_frame' in locals() else self.attendance_frame, 
                                 text=f"Could not load subject attendance: {str(err)}",
                                 font=("Arial", 12), fg="red", bg="white")
            error_label.pack(pady=10)
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()
    
    def show_assignments(self):
        """Show assignments for the student"""
        # Reset section visibility
        self.sections = {k: False for k in self.sections}
        self.sections["assignments"] = True
        
        # Clear content frame
        for widget in self.content_frame.winfo_children():
            if widget != self.filter_frame:
                widget.destroy()
        
        # Create assignments frame
        assignments_frame = tk.Frame(self.content_frame, bg="white")
        assignments_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Title
        title_label = tk.Label(assignments_frame, text="Assignments", 
                             font=("Arial", 16, "bold"), bg="white")
        title_label.pack(pady=10)
        
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            # Check if assignments table exists
            cursor.execute("""
                SELECT COUNT(*) as count
                FROM information_schema.tables
                WHERE table_schema = %s AND table_name = 'assignments'
            """, (self.db_config['database'],))
            
            if cursor.fetchone()['count'] == 0:
                # Table doesn't exist
                no_data_label = tk.Label(assignments_frame,
                                      text="Assignments feature not available yet",
                                      font=("Arial", 14),
                                      bg="white")
                no_data_label.pack(pady=20)
                return
            
            # Create treeview for assignments
            columns = ("subject", "title", "due_date", "download")
            tree = ttk.Treeview(assignments_frame, columns=columns, show="headings", height=15)
            
            # Configure columns
            tree.heading("subject", text="Subject")
            tree.heading("title", text="Assignment Title")
            tree.heading("due_date", text="Due Date")
            tree.heading("download", text="Action")
            
            tree.column("subject", width=150, anchor="w")
            tree.column("title", width=300, anchor="w")
            tree.column("due_date", width=100, anchor="center")
            tree.column("download", width=100, anchor="center")
            
            # Add scrollbar
            scrollbar = ttk.Scrollbar(assignments_frame, orient="vertical", command=tree.yview)
            tree.configure(yscrollcommand=scrollbar.set)
            scrollbar.pack(side="right", fill="y")
            tree.pack(fill="both", expand=True, pady=10)
            
            # Get assignments for the student's division
            if self.student_data:
                division = self.student_data.get('division', '')
                subdivision = self.student_data.get('subdivision', '')
                
                # Query to get assignments that match student's division/subdivision
                query = """
                    SELECT a.*, s.subject_name
                    FROM assignments a
                    JOIN subjects s ON a.subject_id = s.subject_id
                    WHERE (a.division = %s OR a.division = 'All')
                    AND (a.subdivision = %s OR a.subdivision = 'All')
                    AND (a.due_date >= CURDATE() OR a.due_date IS NULL)
                """
                
                params = [division, subdivision]
                
                # Add subject filter if selected
                if self.subject_var.get() != "All Subjects" and self.subject_var.get() in self.subject_ids:
                    query += " AND a.subject_id = %s"
                    params.append(self.subject_ids[self.subject_var.get()])
                
                query += " ORDER BY a.due_date ASC"
                
                cursor.execute(query, tuple(params))
                assignments_data = cursor.fetchall()
                
                if not assignments_data:
                    tree.insert("", "end", values=("No assignments found", "", "", ""))
                else:
                    # Add data rows
                    for assignment in assignments_data:
                        # Format due date
                        if assignment.get('due_date'):
                            due_date = assignment['due_date'].strftime("%d-%m-%Y")
                        else:
                            due_date = "No deadline"
                        
                        # Add assignment to tree
                        item_id = tree.insert("", "end", values=(
                            assignment['subject_name'],
                            assignment['title'],
                            due_date,
                            "Download" if assignment.get('file_path') else "No file"
                        ))
                        
                        # Store assignment ID in the item for download reference
                        tree.item(item_id, tags=(str(assignment['id']),))
            
            # Bind click event for download button
            tree.bind("<Double-1>", lambda event: self.download_assignment(event, tree, assignments_data))
            
        except mysql.connector.Error as err:
            print(f"Error loading assignments: {err}")
            error_label = tk.Label(assignments_frame,
                                  text=f"Could not load assignments: {str(err)}",
                                  font=("Arial", 12),
                                  fg="red",
                                  bg="white")
            error_label.pack(pady=10)
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()
    
    def download_assignment(self, event, tree, assignments_data):
        """Download assignment file on double click"""
        try:
            # Get selection
            selection = tree.selection()
            if not selection:
                return
            
            # Get item
            item = tree.item(selection[0])
            
            # Get assignment ID from tags
            if not item['tags']:
                return
            
            assignment_id = int(item['tags'][0])
            
            # Find assignment in data
            assignment = None
            for a in assignments_data:
                if a['id'] == assignment_id:
                    assignment = a
                    break
            
            if not assignment or not assignment.get('file_path'):
                messagebox.showinfo("Info", "No file available for this assignment.")
                return
            
            # Ask user where to save the file
            file_path = assignment['file_path']
            file_name = os.path.basename(file_path)
            
            # Ask user for save location
            save_path = filedialog.asksaveasfilename(
                defaultextension=".*",
                initialfile=file_name,
                title="Save Assignment File"
            )
            
            if not save_path:
                return  # User canceled
            
            # Copy file to destination
            if os.path.exists(file_path):
                shutil.copy2(file_path, save_path)
                messagebox.showinfo("Success", f"Assignment file saved to:\n{save_path}")
            else:
                messagebox.showerror("Error", "Assignment file not found on server.")
                
        except Exception as e:
            print(f"Error downloading assignment: {e}")
            messagebox.showerror("Error", f"Could not download assignment: {str(e)}")
    
    def show_results(self):
        """Show results for the student"""
        # Reset section visibility
        self.sections = {k: False for k in self.sections}
        self.sections["results"] = True
        
        # Clear content frame
        for widget in self.content_frame.winfo_children():
            if widget != self.filter_frame:
                widget.destroy()
        
        # Create results frame
        results_frame = tk.Frame(self.content_frame, bg="white")
        results_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Title
        title_label = tk.Label(results_frame, text="Results", 
                             font=("Arial", 16, "bold"), bg="white")
        title_label.pack(pady=10)
        
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            # Check if results table exists
            cursor.execute("""
                SELECT COUNT(*) as count
                FROM information_schema.tables
                WHERE table_schema = %s AND table_name = 'results'
            """, (self.db_config['database'],))
            
            if cursor.fetchone()['count'] == 0:
                # Table doesn't exist
                no_data_label = tk.Label(results_frame,
                                      text="Results feature not available yet",
                                      font=("Arial", 14),
                                      bg="white")
                no_data_label.pack(pady=20)
                return
            
            # Create treeview for results
            columns = ("subject", "title", "description", "date", "actions")
            tree = ttk.Treeview(results_frame, columns=columns, show="headings", height=15)
            
            # Configure columns
            tree.heading("subject", text="Subject")
            tree.heading("title", text="Title")
            tree.heading("description", text="Description")
            tree.heading("date", text="Date")
            tree.heading("actions", text="Actions")
            
            tree.column("subject", width=150, anchor="w")
            tree.column("title", width=200, anchor="w")
            tree.column("description", width=300, anchor="w")
            tree.column("date", width=100, anchor="center")
            tree.column("actions", width=100, anchor="center")
            
            # Add scrollbar
            scrollbar = ttk.Scrollbar(results_frame, orient="vertical", command=tree.yview)
            tree.configure(yscrollcommand=scrollbar.set)
            scrollbar.pack(side="right", fill="y")
            tree.pack(fill="both", expand=True, pady=10)
            
            # Get results that match student's division/subdivision
            if self.student_data:
                division = self.student_data.get('division', '')
                subdivision = self.student_data.get('subdivision', '')
                
                query = """
                    SELECT r.*, s.subject_name
                    FROM results r
                    JOIN subjects s ON r.subject_id = s.subject_id
                    WHERE (r.division = %s OR r.division = 'All')
                    AND (r.subdivision = %s OR r.subdivision = 'All')
                """
                
                params = [division, subdivision]
                
                # Add subject filter if selected
                if self.subject_var.get() != "All Subjects" and self.subject_var.get() in self.subject_ids:
                    query += " AND r.subject_id = %s"
                    params.append(self.subject_ids[self.subject_var.get()])
                
                query += " ORDER BY r.date_uploaded DESC"
                
                cursor.execute(query, tuple(params))
                results = cursor.fetchall()
                
                if not results:
                    tree.insert("", "end", values=("No results found", "", "", "", ""))
                else:
                    # Add data rows
                    for result in results:
                        # Format date
                        date_str = result['date_uploaded'].strftime("%d-%m-%Y") if result.get('date_uploaded') else "N/A"
                        
                        # Insert result data
                        item_id = tree.insert("", "end", values=(
                            result['subject_name'],
                            result['title'],
                            result['description'],
                            date_str,
                            "Download" if result.get('file_path') else "No file"
                        ))
                        
                        # Store file path in the item for download reference
                        if result.get('file_path'):
                            tree.item(item_id, tags=(result['file_path'],))
            
            # Bind click event for download button
            tree.bind("<Double-1>", lambda event: self.download_result_file(event, tree))
        
        except mysql.connector.Error as err:
            print(f"Error loading results: {err}")
            error_label = tk.Label(results_frame,
                                  text=f"Could not load results: {str(err)}",
                                  font=("Arial", 12),
                                  fg="red",
                                  bg="white")
            error_label.pack(pady=10)
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()
    
    def download_result_file(self, event, tree):
        """Download result file on double click"""
        try:
            # Get selection
            selection = tree.selection()
            if not selection:
                return
            
            # Get item
            item = tree.item(selection[0])
            
            # Get file path from tags
            if not item['tags']:
                return
            
            file_path = item['tags'][0]
            if not file_path or not os.path.exists(file_path):
                messagebox.showinfo("Info", "No file available for this result.")
                return
            
            # Ask user where to save the file
            file_name = os.path.basename(file_path)
            
            # Ask user for save location
            save_path = filedialog.asksaveasfilename(
                defaultextension=".*",
                initialfile=file_name,
                title="Save Result File"
            )
            
            if not save_path:
                return  # User canceled
            
            # Copy file to destination
            shutil.copy2(file_path, save_path)
            messagebox.showinfo("Success", f"Result file saved to:\n{save_path}")
                
        except Exception as e:
            print(f"Error downloading result file: {e}")
            messagebox.showerror("Error", f"Could not download file: {str(e)}")
    
    def get_profile_data(self):
        """Get student profile data"""
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            # Check if student_profiles table exists
            cursor.execute("""
                SELECT COUNT(*) as count
                FROM information_schema.tables
                WHERE table_schema = %s AND table_name = 'student_profiles'
            """, (self.db_config['database'],))
            
            table_exists = cursor.fetchone()['count'] > 0
            
            if not table_exists:
                return None
            
            # Get profile data
            cursor.execute("""
                SELECT * FROM student_profiles WHERE student_id = %s
            """, (self.student_id,))
            
            profile = cursor.fetchone()
            return profile
            
        except mysql.connector.Error as err:
            print(f"Error getting profile data: {err}")
            return None
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()
    
    def send_verification_email(self, email, otp):
        """Send OTP verification email"""
        try:
            sender_email = "ghostglitch1298@gmail.com"  # Replace with your email
            sender_password = "Imported1298"  # Replace with app password 
            
            # Create message
            message = MIMEMultipart()
            message["From"] = sender_email
            message["To"] = email
            message["Subject"] = "Email Verification Code - Face Recognition Attendance System"
            
            # Email body
            body = f"""
            <html>
            <body>
            <h2>Email Verification Code</h2>
            <p>Hello {self.student_data['name']},</p>
            <p>Your verification code for email verification is: <strong>{otp}</strong></p>
            <p>This code will expire in 10 minutes.</p>
            <p>Thank you,<br>Face Recognition Attendance System</p>
            </body>
            </html>
            """
            
            # Attach HTML content
            message.attach(MIMEText(body, "html"))
            
            # Create SMTP session
            server = smtplib.SMTP("smtp.gmail.com", 587)
            server.starttls()  # Secure the connection
            
            # Log in and send email
            server.login(sender_email, sender_password)
            server.sendmail(sender_email, email, message.as_string())
            server.quit()
            
            return True
        except Exception as e:
            print(f"Error sending email: {e}")
            return False
    
    def update_profile_email(self, email):
        """Update student profile email"""
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor()
            
            # Check if profile exists
            cursor.execute("""
                SELECT COUNT(*) FROM student_profiles WHERE student_id = %s
            """, (self.student_id,))
            
            profile_exists = cursor.fetchone()[0] > 0
            
            if profile_exists:
                # Update profile
                cursor.execute("""
                    UPDATE student_profiles 
                    SET email = %s, last_updated = CURRENT_TIMESTAMP
                    WHERE student_id = %s
                """, (email, self.student_id))
            else:
                # Create profile
                cursor.execute("""
                    INSERT INTO student_profiles (student_id, email, last_updated)
                    VALUES (%s, %s, CURRENT_TIMESTAMP)
                """, (self.student_id, email))
            
            conn.commit()
            return True
            
        except mysql.connector.Error as err:
            print(f"Error updating profile email: {err}")
            return False
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()
    
    def update_profile_image(self, image_path):
        """Update student profile image"""
        try:
            # Read image file
            with open(image_path, 'rb') as file:
                binary_data = file.read()
            
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor()
            
            # Check if profile exists
            cursor.execute("""
                SELECT COUNT(*) FROM student_profiles WHERE student_id = %s
            """, (self.student_id,))
            
            profile_exists = cursor.fetchone()[0] > 0
            
            if profile_exists:
                # Update profile image
                cursor.execute("""
                    UPDATE student_profiles 
                    SET profile_image = %s, last_updated = CURRENT_TIMESTAMP
                    WHERE student_id = %s
                """, (binary_data, self.student_id))
            else:
                # Create profile with image
                cursor.execute("""
                    INSERT INTO student_profiles (student_id, profile_image, last_updated)
                    VALUES (%s, %s, CURRENT_TIMESTAMP)
                """, (self.student_id, binary_data))
            
            conn.commit()
            return True
            
        except Exception as e:
            print(f"Error updating profile image: {e}")
            return False
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()
    
    def open_profile_manager(self):
        """Open the profile manager dialog with scrollbar"""
        try:
            profile_window = tk.Toplevel(self.root)
            profile_window.title("Profile Manager")
            profile_window.geometry("600x500")
            profile_window.grab_set()  # Make window modal
            
            # Create a canvas with scrollbar
            canvas = tk.Canvas(profile_window)
            scrollbar = ttk.Scrollbar(profile_window, orient="vertical", command=canvas.yview)
            scrollable_frame = ttk.Frame(canvas)
            
            scrollable_frame.bind(
                "<Configure>",
                lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
            )
            
            canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
            canvas.configure(yscrollcommand=scrollbar.set)
            
            canvas.pack(side="left", fill="both", expand=True)
            scrollbar.pack(side="right", fill="y")
            
            # Get student profile info
            profile_data = self.get_profile_data()
            
            # Main frame
            main_frame = tk.Frame(scrollable_frame, bg="white", padx=20, pady=20)
            main_frame.pack(fill="both", expand=True)
            
            # Title
            tk.Label(main_frame, 
                   text="Profile Manager", 
                   font=("Arial", 16, "bold"),
                   bg="white").pack(pady=(0, 20))
            
            # Profile image section
            image_frame = tk.Frame(main_frame, bg="white")
            image_frame.pack(fill="x", pady=10)
            
            # Current profile image or placeholder
            current_img = self.load_profile_picture()
            if current_img:
                img_label = tk.Label(image_frame, image=current_img, bg="white")
                img_label.image = current_img
                img_label.pack(side="left", padx=(0, 20))
            
            # Image selection
            img_btn_frame = tk.Frame(image_frame, bg="white")
            img_btn_frame.pack(side="left")
            
            tk.Label(img_btn_frame, 
                   text="Profile Image", 
                   font=("Arial", 12, "bold"),
                   bg="white").pack(anchor="w")
            
            def select_image():
                file_path = filedialog.askopenfilename(
                    title="Select Profile Image",
                    filetypes=(("Image files", "*.jpg *.jpeg *.png"), ("All files", "*.*"))
                )
                if file_path:
                    # Update profile image
                    if self.update_profile_image(file_path):
                        messagebox.showinfo("Success", "Profile image updated successfully!")
                        # Refresh image
                        new_img = self.load_profile_picture()
                        if new_img and 'img_label' in locals():
                            img_label.configure(image=new_img)
                            img_label.image = new_img
                    else:
                        messagebox.showerror("Error", "Failed to update profile image.")
            
            upload_btn = tk.Button(img_btn_frame, 
                                 text="Upload New Image", 
                                 command=select_image,
                                 bg="#1e3d6b", fg="white",
                                 padx=10, pady=5)
            upload_btn.pack(pady=5)
            
            # Email verification section
            email_frame = tk.Frame(main_frame, bg="white")
            email_frame.pack(fill="x", pady=20)
            
            tk.Label(email_frame, 
                   text="Email Address", 
                   font=("Arial", 12, "bold"),
                   bg="white").pack(anchor="w")
            
            # Current email if exists
            current_email = profile_data.get('email', '') if profile_data else ''
            email_var = tk.StringVar(value=current_email)
            
            email_entry = tk.Entry(email_frame, 
                                 textvariable=email_var,
                                 font=("Arial", 12),
                                 width=30)
            email_entry.pack(side="left", pady=5)
            
            # OTP data
            otp_data = {'code': '', 'email': ''}
            
            # Create verify frame but don't show it yet
            verify_frame = tk.Frame(main_frame, bg="white")
            
            tk.Label(verify_frame, 
                   text="Enter Verification Code", 
                   font=("Arial", 12, "bold"),
                   bg="white").pack(anchor="w")
            
            otp_var = tk.StringVar()
            otp_entry = tk.Entry(verify_frame, 
                               textvariable=otp_var,
                               font=("Arial", 12),
                               width=10)
            otp_entry.pack(side="left", pady=5)
            
            # Send verification email
            def send_verification():
                email = email_var.get().strip()
                if not email or '@' not in email:
                    messagebox.showerror("Error", "Please enter a valid email address!")
                    return
                
                # Generate OTP
                otp = ''.join(random.choices(string.digits, k=6))
                otp_data['code'] = otp
                otp_data['email'] = email
                
                # Show verification frame
                verify_frame.pack(fill="x", pady=5)
                
                # Try to send email
                if self.send_verification_email(email, otp):
                    messagebox.showinfo("OTP Sent", f"Verification code sent to {email}.\nPlease check your email.")
                else:
                    messagebox.showerror("Error", "Failed to send verification email. Please try again or contact support.")
            
            verify_btn = tk.Button(email_frame,
                                 text="Verify Email", 
                                 command=send_verification,
                                 bg="#1e3d6b", fg="white",
                                 padx=10, pady=5)
            verify_btn.pack(side="left", padx=10)
            
            # Verify OTP
            def verify_otp():
                entered_otp = otp_var.get().strip()
                if not entered_otp:
                    messagebox.showerror("Error", "Please enter the verification code!")
                    return
                
                if entered_otp == otp_data['code']:
                    # Update email in database
                    if self.update_profile_email(otp_data['email']):
                        messagebox.showinfo("Success", "Email verified and updated successfully!")
                        verify_frame.pack_forget()  # Hide verification frame
                    else:
                        messagebox.showerror("Error", "Failed to update email in database.")
                else:
                    messagebox.showerror("Error", "Incorrect verification code. Please try again.")
            
            confirm_btn = tk.Button(verify_frame,
                                  text="Confirm", 
                                  command=verify_otp,
                                  bg="#1e3d6b", fg="white",
                                  padx=10, pady=5)
            confirm_btn.pack(side="left", padx=10)
            
            # Password change section
            password_frame = tk.Frame(main_frame, bg="white")
            password_frame.pack(fill="x", pady=20)
            
            tk.Label(password_frame, 
                   text="Change Password", 
                   font=("Arial", 12, "bold"),
                   bg="white").pack(anchor="w", pady=(0, 10))
            
            # Current password
            current_pwd_frame = tk.Frame(password_frame, bg="white")
            current_pwd_frame.pack(fill="x", pady=5)
            
            tk.Label(current_pwd_frame, 
                   text="Current Password:", 
                   width=20,
                   anchor="e",
                   font=("Arial", 12),
                   bg="white").pack(side="left")
            
            current_pwd_var = tk.StringVar()
            current_pwd_entry = tk.Entry(current_pwd_frame, 
                                       textvariable=current_pwd_var,
                                       font=("Arial", 12),
                                       width=20,
                                       show="*")
            current_pwd_entry.pack(side="left", padx=10)
            
            # New password
            new_pwd_frame = tk.Frame(password_frame, bg="white")
            new_pwd_frame.pack(fill="x", pady=5)
            
            tk.Label(new_pwd_frame, 
                   text="New Password:", 
                   width=20,
                   anchor="e",
                   font=("Arial", 12),
                   bg="white").pack(side="left")
            
            new_pwd_var = tk.StringVar()
            new_pwd_entry = tk.Entry(new_pwd_frame, 
                                   textvariable=new_pwd_var,
                                   font=("Arial", 12),
                                   width=20,
                                   show="*")
            new_pwd_entry.pack(side="left", padx=10)
            
            # Confirm new password
            confirm_pwd_frame = tk.Frame(password_frame, bg="white")
            confirm_pwd_frame.pack(fill="x", pady=5)
            
            tk.Label(confirm_pwd_frame, 
                   text="Confirm Password:", 
                   width=20,
                   anchor="e",
                   font=("Arial", 12),
                   bg="white").pack(side="left")
            
            confirm_pwd_var = tk.StringVar()
            confirm_pwd_entry = tk.Entry(confirm_pwd_frame, 
                                       textvariable=confirm_pwd_var,
                                       font=("Arial", 12),
                                       width=20,
                                       show="*")
            confirm_pwd_entry.pack(side="left", padx=10)
            
            # Change password function
            def change_password():
                current = current_pwd_var.get()
                new = new_pwd_var.get()
                confirm = confirm_pwd_var.get()
                
                if not current or not new or not confirm:
                    messagebox.showerror("Error", "All password fields are required!")
                    return
                
                if new != confirm:
                    messagebox.showerror("Error", "New passwords do not match!")
                    return
                
                if len(new) < 6:
                    messagebox.showerror("Error", "Password must be at least 6 characters!")
                    return
                
                try:
                    conn = mysql.connector.connect(**self.db_config)
                    cursor = conn.cursor(dictionary=True)
                    
                    # Check student_auth table structure
                    cursor.execute("""
                        SELECT COLUMN_NAME 
                        FROM INFORMATION_SCHEMA.COLUMNS
                        WHERE TABLE_SCHEMA = %s AND TABLE_NAME = 'student_auth'
                    """, (self.db_config['database'],))
                    
                    columns = [col['COLUMN_NAME'].lower() for col in cursor.fetchall()]
                    print(f"Auth table columns: {columns}")
                    
                    # Determine which column to use for student identification
                    if 'username' in columns:
                        student_username = f"{self.student_data['name']}_{self.student_data['roll_no']}"
                        id_column = 'username'
                        id_value = student_username
                    elif 'student_id' in columns:
                        id_column = 'student_id'
                        id_value = self.student_id
                    else:
                        # If no suitable column found
                        messagebox.showerror("Error", "Cannot identify correct authentication column.")
                        return
                    
                    # Check if student_auth table exists
                    cursor.execute("""
                        SELECT COUNT(*) as count
                        FROM information_schema.tables
                        WHERE table_schema = %s AND table_name = 'student_auth'
                    """, (self.db_config['database'],))
                    
                    if cursor.fetchone()['count'] == 0:
                        messagebox.showerror("Error", "Authentication system not available.")
                        return
                    
                    # Verify current password
                    cursor.execute(f"""
                        SELECT * FROM student_auth 
                        WHERE {id_column} = %s
                    """, (id_value,))
                    
                    auth_data = cursor.fetchone()
                    
                    if not auth_data:
                        messagebox.showerror("Error", "Authentication data not found!")
                        return
                    
                    # Verify current password
                    import bcrypt
                    current_pwd_bytes = current.encode('utf-8')
                    stored_hash_bytes = auth_data['password'].encode('utf-8') if isinstance(auth_data['password'], str) else auth_data['password']
                    
                    if not bcrypt.checkpw(current_pwd_bytes, stored_hash_bytes):
                        messagebox.showerror("Error", "Current password is incorrect!")
                        return
                    
                    # Hash new password
                    new_pwd_bytes = new.encode('utf-8')
                    hashed_pwd = bcrypt.hashpw(new_pwd_bytes, bcrypt.gensalt())
                    
                    # Update password
                    cursor.execute(f"""
                        UPDATE student_auth 
                        SET password = %s 
                        WHERE {id_column} = %s
                    """, (hashed_pwd, id_value))
                    
                    conn.commit()
                    messagebox.showinfo("Success", "Password changed successfully!")
                    
                    # Clear password fields
                    current_pwd_var.set("")
                    new_pwd_var.set("")
                    confirm_pwd_var.set("")
                    
                except Exception as e:
                    print(f"Error changing password: {e}")
                    messagebox.showerror("Error", f"Could not change password: {str(e)}")
                finally:
                    if 'conn' in locals() and conn.is_connected():
                        cursor.close()
                        conn.close()
            
            # Add change password button
            change_pwd_btn = tk.Button(password_frame, 
                                     text="Change Password", 
                                     command=change_password,
                                     bg="#1e3d6b", fg="white",
                                     font=("Arial", 12),
                                     padx=10, pady=5)
            change_pwd_btn.pack(pady=15)
            
            # Close button at bottom
            close_btn = tk.Button(main_frame, 
                                text="Close", 
                                command=profile_window.destroy,
                                bg="#e74c3c", fg="white",
                                font=("Arial", 12),
                                padx=20, pady=5)
            close_btn.pack(pady=20)
            
        except Exception as e:
            print(f"Error opening profile manager: {e}")
            messagebox.showerror("Error", f"Could not open profile manager: {str(e)}")
    
    def logout(self):
        """Log out and return to login page"""
        if messagebox.askyesno("Logout", "Are you sure you want to logout?"):
            # Clear any image references before destroying
            if hasattr(self, 'photoimg_bg'):
                self.photoimg_bg = None
            if hasattr(self, 'logo_photo'):
                self.logo_photo = None
                
            self.root.destroy()  # Close current window
            
            # Import login module and create new login window
            try:
                from login import Login
                import tkinter as tk
                
                # Create new root and login window
                new_root = tk.Tk()
                login_app = Login(new_root)
                new_root.mainloop()
            except Exception as e:
                print(f"Error returning to login: {e}")
                # If login fails, just exit cleanly
                import sys
                sys.exit(0)


if __name__ == "__main__":
    # For testing purposes only
    root = tk.Tk()
    student_id = 1  # Test with student ID 1
    app = StudentDashboard(root, student_id)
    root.mainloop()