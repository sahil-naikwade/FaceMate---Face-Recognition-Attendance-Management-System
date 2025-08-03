import os
import mysql.connector
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

class AttendanceRecords:
    def __init__(self, root, user_role="admin", user_id=None):
        self.root = root
        self.root.title("Smart Attendance Dashboard")
        self.root.geometry("1400x800")
        self.root.state('zoomed')

        # User role and ID for role-based access
        self.user_role = user_role.lower() if user_role else "admin"
        self.user_id = user_id
        
        print(f"AttendanceRecords initialized with role={self.user_role}, id={self.user_id}")

        # Database configuration
        self.db_config = {
            "host": "localhost",
            "user": "root",
            "password": "Sahil@2004",
            "database": "face_recognizer"
        }

        # Filter states
        self.current_year = "All Years"
        self.current_division = "All Divisions"
        self.current_subdivision = "All Subdivisions"
        self.current_subject = None

        # Initialize UI components
        self.create_header()
        self.create_filter_controls()
        self.create_main_content()
        self.load_subjects()  # Now uses role-based filtering
        self.update_overview_stats()

        # Initialize dropdowns after creation
        self.year_var.set("All Years")
        self.division_var.set("All Divisions")
        self.subdivision_var.set("All Subdivisions")
        
        # Debug teacher assignments if in teacher mode
        if self.user_role == 'teacher' and self.user_id is not None:
            self.debug_teacher_assignments(self.user_id)

    def debug_teacher_assignments(self, teacher_id):
        """Detailed diagnostic function for teacher subject assignments"""
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            print(f"\n===== DETAILED DEBUG: TEACHER {teacher_id} ASSIGNMENTS =====")
            
            # Get basic teacher info
            cursor.execute("SELECT * FROM teachers WHERE teacher_id = %s", (teacher_id,))
            teacher = cursor.fetchone()
            if teacher:
                print(f"Teacher: {teacher['username']}, ID: {teacher['teacher_id']}")
                print(f"Direct subject_id: {teacher['subject_id']}")
                
                # Show all subjects for reference
                cursor.execute("SELECT subject_id, subject_name FROM subjects ORDER BY subject_id")
                all_subjects = cursor.fetchall()
                print("\nAll subjects in database:")
                for subj in all_subjects:
                    print(f"  ID: {subj['subject_id']} - Name: {subj['subject_name']}")
                
                # Junction table check
                cursor.execute("""
                    SELECT ts.*, s.subject_name 
                    FROM teacher_subjects ts
                    JOIN subjects s ON ts.subject_id = s.subject_id
                    WHERE ts.teacher_id = %s
                """, (teacher_id,))
                
                junction_subjects = cursor.fetchall()
                if junction_subjects:
                    print(f"\nJunction table assignments ({len(junction_subjects)}):")
                    for subj in junction_subjects:
                        print(f"  - {subj['subject_name']} (ID: {subj['subject_id']})")
                else:
                    print("\nNo subjects found in junction table")
                
            else:
                print(f"No teacher found with ID {teacher_id}")
            
            print("===== END DETAILED DEBUG =====\n")
            
        except Exception as e:
            print(f"Debug error: {e}")
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()

    def create_header(self):
        """Create dashboard header"""
        header = tk.Frame(self.root, bg="#2c3e50", height=70)
        header.pack(fill=tk.X)
        
        tk.Label(header, 
                text="Smart Attendance Dashboard", 
                font=("Roboto", 22, "bold"), 
                bg="#2c3e50", 
                fg="white").pack(side=tk.LEFT, padx=20)
        
        # Add user role and ID info if in teacher mode
        if self.user_role == 'teacher' and self.user_id is not None:
            try:
                conn = mysql.connector.connect(**self.db_config)
                cursor = conn.cursor(dictionary=True)
                cursor.execute("SELECT username FROM teachers WHERE teacher_id = %s", (self.user_id,))
                result = cursor.fetchone()
                if result:
                    teacher_info = f"Teacher: {result['username']} (ID: {self.user_id})"
                    tk.Label(header, 
                            text=teacher_info,
                            font=("Roboto", 12, "italic"), 
                            bg="#2c3e50", 
                            fg="#3498db").pack(side=tk.RIGHT, padx=20)
            except Exception as e:
                print(f"Error loading teacher info: {e}")
            finally:
                if 'conn' in locals() and conn.is_connected():
                    cursor.close()
                    conn.close()
        
        tk.Label(header, 
                text=datetime.now().strftime("%A, %d %B %Y"),
                font=("Roboto", 12), 
                bg="#2c3e50", 
                fg="white").pack(side=tk.RIGHT, padx=20)

    def create_filter_controls(self):
        """Create filter controls with proper styling"""
        filter_frame = tk.Frame(self.root, bg="#f5f5f5")
        filter_frame.pack(fill=tk.X, padx=20, pady=10)

        # Subject Filter
        tk.Label(filter_frame, text="Subject:", font=("Roboto", 12), bg="#f5f5f5").pack(side=tk.LEFT, padx=5)
        self.subject_var = tk.StringVar()
        self.subject_dropdown = ttk.Combobox(
            filter_frame,
            textvariable=self.subject_var,
            state="readonly",
            font=("Roboto", 12),
            width=25
        )
        self.subject_dropdown.pack(side=tk.LEFT, padx=5)
        self.subject_dropdown.bind("<<ComboboxSelected>>", self.load_subject_data)

        # Year Filter
        tk.Label(filter_frame, text="Year:", font=("Roboto", 12), bg="#f5f5f5").pack(side=tk.LEFT, padx=5)
        self.year_var = tk.StringVar()
        self.year_dropdown = ttk.Combobox(
            filter_frame,
            textvariable=self.year_var,
            values=["All Years", "1", "2", "3", "4"],
            state="readonly",
            font=("Roboto", 12),
            width=10
        )
        self.year_dropdown.pack(side=tk.LEFT, padx=5)
        self.year_dropdown.bind("<<ComboboxSelected>>", self.load_subject_data)

        # Division Filter
        tk.Label(filter_frame, text="Division:", font=("Roboto", 12), bg="#f5f5f5").pack(side=tk.LEFT, padx=5)
        self.division_var = tk.StringVar()
        self.division_dropdown = ttk.Combobox(
            filter_frame,
            textvariable=self.division_var,
            values=["All Divisions", "A", "B"],
            state="readonly",
            font=("Roboto", 12),
            width=10
        )
        self.division_dropdown.pack(side=tk.LEFT, padx=5)
        self.division_dropdown.bind("<<ComboboxSelected>>", self.update_subdivision_options)

        # Subdivision Filter
        tk.Label(filter_frame, text="Subdivision:", font=("Roboto", 12), bg="#f5f5f5").pack(side=tk.LEFT, padx=5)
        self.subdivision_var = tk.StringVar()
        self.subdivision_dropdown = ttk.Combobox(
            filter_frame,
            textvariable=self.subdivision_var,
            state="readonly",
            font=("Roboto", 12),
            width=10
        )
        self.subdivision_dropdown.pack(side=tk.LEFT, padx=5)
        self.subdivision_dropdown['values'] = ["All Subdivisions"]
        self.subdivision_dropdown.bind("<<ComboboxSelected>>", self.load_subject_data)

        # Export Button
        export_btn = ttk.Button(
            filter_frame,
            text="Export to Excel",
            command=self.export_excel
        )
        export_btn.pack(side=tk.RIGHT, padx=5)

    def update_subdivision_options(self, event=None):
        """Update subdivision options based on selected division"""
        division = self.division_var.get()
        subdivisions = {
            "A": ["All Subdivisions", "A1", "A2", "A3"],
            "B": ["All Subdivisions", "B1", "B2", "B3"],
        }.get(division, ["All Subdivisions"])
        
        self.subdivision_dropdown['values'] = subdivisions
        self.subdivision_var.set("All Subdivisions")
        self.load_subject_data()

    def create_main_content(self):
        """Create main content area with properly initialized components"""
        main_frame = tk.Frame(self.root, bg="#f5f5f5")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        # Stats cards
        self.create_stats_cards(main_frame)
        
        # Visualization area
        self.create_visualization_area(main_frame)

    def create_stats_cards(self, parent):
        """Create statistics cards with valid options"""
        stats_frame = tk.Frame(parent, bg="#f5f5f5")
        stats_frame.pack(fill=tk.X, pady=(0, 15))

        # Card configuration
        card_config = {
            "bg": "white",
            "bd": 1,
            "relief": tk.RIDGE,
            "padx": 5,
            "pady": 5
        }

        # Total Students Card
        total_card = tk.Frame(stats_frame, **card_config)
        total_card.pack(side=tk.LEFT, expand=True, fill=tk.BOTH, padx=5)
        tk.Label(total_card, text="Total Students", font=("Roboto", 12)).pack()
        self.total_value = tk.Label(total_card, text="0", font=("Roboto", 24, "bold"))
        self.total_value.pack()

        # Present Today Card
        present_card = tk.Frame(stats_frame, **card_config)
        present_card.pack(side=tk.LEFT, expand=True, fill=tk.BOTH, padx=5)
        tk.Label(present_card, text="Present Today", font=("Roboto", 12)).pack()
        self.present_value = tk.Label(present_card, text="0", font=("Roboto", 24, "bold"), fg="#27ae60")
        self.present_value.pack()

        # Absent Today Card
        absent_card = tk.Frame(stats_frame, **card_config)
        absent_card.pack(side=tk.LEFT, expand=True, fill=tk.BOTH, padx=5)
        tk.Label(absent_card, text="Absent Today", font=("Roboto", 12)).pack()
        self.absent_value = tk.Label(absent_card, text="0", font=("Roboto", 24, "bold"), fg="#e74c3c")
        self.absent_value.pack()

        # Attendance % Card
        attendance_card = tk.Frame(stats_frame, **card_config)
        attendance_card.pack(side=tk.LEFT, expand=True, fill=tk.BOTH, padx=5)
        tk.Label(attendance_card, text="Attendance %", font=("Roboto", 12)).pack()
        self.attendance_percent = tk.Label(attendance_card, text="0%", font=("Roboto", 24, "bold"))
        self.attendance_percent.pack()

    def create_visualization_area(self, parent):
        """Create visualization area with properly initialized Treeview"""
        viz_frame = tk.Frame(parent, bg="#f5f5f5")
        viz_frame.pack(fill=tk.BOTH, expand=True)

        # Table Frame
        table_frame = tk.Frame(viz_frame, bg="white", bd=1, relief=tk.RIDGE)
        table_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 15))

        # Initialize Treeview with year column
        self.tree = ttk.Treeview(
            table_frame, 
            columns=("id", "name", "roll", "year", "division", "subdivision", "status"), 
            show="headings",
            height=15
        )
        
        # Configure columns
        self.tree.heading("id", text="ID", anchor=tk.CENTER)
        self.tree.heading("name", text="Name", anchor=tk.CENTER)
        self.tree.heading("roll", text="Roll No", anchor=tk.CENTER)
        self.tree.heading("year", text="Year", anchor=tk.CENTER)
        self.tree.heading("division", text="Division", anchor=tk.CENTER)
        self.tree.heading("subdivision", text="Subdivision", anchor=tk.CENTER)
        self.tree.heading("status", text="Status", anchor=tk.CENTER)

        self.tree.column("id", width=50, anchor=tk.CENTER)
        self.tree.column("name", width=150, anchor=tk.CENTER)
        self.tree.column("roll", width=80, anchor=tk.CENTER)
        self.tree.column("year", width=50, anchor=tk.CENTER)
        self.tree.column("division", width=80, anchor=tk.CENTER)
        self.tree.column("subdivision", width=100, anchor=tk.CENTER)
        self.tree.column("status", width=80, anchor=tk.CENTER)

        # Add scrollbars
        scroll_y = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        scroll_x = ttk.Scrollbar(table_frame, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
        
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        scroll_x.pack(side=tk.BOTTOM, fill=tk.X)
        self.tree.pack(fill=tk.BOTH, expand=True)

        # Chart Frame
        chart_frame = tk.Frame(viz_frame, bg="white", bd=1, relief=tk.RIDGE)
        chart_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        self.figure = Figure(figsize=(6, 5), dpi=100)
        self.chart = self.figure.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.figure, chart_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def load_subjects(self):
        """Load subjects from database based on user role"""
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor()
            
            print(f"Loading subjects for user_role={self.user_role}, user_id={self.user_id}")
            
            if self.user_role == 'admin':
                # Admin sees all subjects
                cursor.execute("SELECT subject_name FROM subjects ORDER BY subject_name")
                subjects = [row[0] for row in cursor.fetchall()]
                print(f"Admin: loaded {len(subjects)} subjects")
            else:
                if self.user_id is None:
                    # Force role to admin if teacher ID is missing
                    print("WARNING: Teacher ID is missing. Showing all subjects.")
                    cursor.execute("SELECT subject_name FROM subjects ORDER BY subject_name")
                    subjects = [row[0] for row in cursor.fetchall()]
                else:
                    # ONLY USE JUNCTION TABLE FOR ALL TEACHERS
                    print(f"Loading junction table subjects for teacher ID {self.user_id}")
                    cursor.execute("""
                        SELECT DISTINCT s.subject_name 
                        FROM subjects s
                        JOIN teacher_subjects ts ON s.subject_id = ts.subject_id
                        WHERE ts.teacher_id = %s
                        ORDER BY s.subject_name
                    """, (self.user_id,))
                    
                    subjects = [row[0] for row in cursor.fetchall()]
                    print(f"Teacher {self.user_id}: Junction table subjects ({len(subjects)}): {', '.join(subjects) if subjects else 'None'}")
                    
                    # If no subjects found in junction table, show message and fallback to all subjects
                    if not subjects:
                        print(f"No junction table subjects found for teacher ID {self.user_id}")
                        
                        # Get additional teacher info for debugging
                        cursor.execute("SELECT username FROM teachers WHERE teacher_id = %s", (self.user_id,))
                        teacher_info = cursor.fetchone()
                        if teacher_info:
                            print(f"Teacher username: {teacher_info[0]}")
                        
                        # Fallback - show all subjects
                        cursor.execute("SELECT subject_name FROM subjects ORDER BY subject_name")
                        subjects = [row[0] for row in cursor.fetchall()]
                        print(f"Fallback: showing all {len(subjects)} subjects")
                        messagebox.showwarning("Warning", f"No subjects assigned to this teacher in junction table. Showing all subjects.")
            
            # Set combobox values
            self.subject_dropdown['values'] = ["Select Subject"] + subjects
            self.subject_var.set("Select Subject")
        except mysql.connector.Error as err:
            messagebox.showerror("Database Error", f"Error loading subjects: {err}")
            print(f"Subject loading error: {err}")
            self.subject_dropdown['values'] = ["Select Subject"]
            self.subject_var.set("Select Subject")
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()

    def load_subject_data(self, event=None):
        """Load data for selected subject with filters"""
        if self.subject_var.get() == "Select Subject":
            return

        self.current_subject = self.subject_var.get()
        self.current_year = self.year_var.get()
        self.current_division = self.division_var.get()
        self.current_subdivision = self.subdivision_var.get()
        
        self.update_table()
        self.update_stats()
        self.update_chart()  # Make sure chart updates AFTER stats

    def build_base_query(self):
        """Build base query with current filters and role-based security"""
        query = """
            SELECT 
                s.id, s.name, s.roll_no, s.year, 
                COALESCE(s.division, '') as division, 
                COALESCE(s.subdivision, '') as subdivision,
                COALESCE(a.status, 'Absent') as status
            FROM student s
            LEFT JOIN attendance a ON s.id = a.student_id
                AND a.subject_id = (SELECT subject_id FROM subjects WHERE subject_name = %s)
                AND a.attendance_date = CURDATE()
            WHERE 1=1
        """
        params = [self.current_subject]

        # Add year filter if not "All Years"
        if self.current_year != "All Years":
            query += " AND s.year = %s"
            params.append(self.current_year)

        if self.current_division != "All Divisions":
            query += " AND s.division = %s"
            params.append(self.current_division)
            
        if self.current_subdivision != "All Subdivisions":
            query += " AND s.subdivision = %s"
            params.append(self.current_subdivision)

        query += " ORDER BY s.roll_no ASC"
        return query, params

    def update_table(self):
        """Update table with filtered data"""
        self.tree.delete(*self.tree.get_children())
        
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            query, params = self.build_base_query()
            cursor.execute(query, params)
            
            results = cursor.fetchall()
            
            for row in results:
                status = row['status']
                rowid = row['id']
                values = (
                    rowid,
                    row['name'],
                    row['roll_no'],
                    row['year'],
                    row['division'],
                    row['subdivision'],
                    status
                )
                
                # Set tag for row coloring
                tag = "present" if status == "Present" else "absent"
                self.tree.insert("", tk.END, values=values, tags=(tag,))
            
            # Configure row colors
            self.tree.tag_configure("present", background="#e8f8f5")
            self.tree.tag_configure("absent", background="#fdedec")
            
        except mysql.connector.Error as err:
            messagebox.showerror("Database Error", f"Error retrieving data: {err}")
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()

    def update_stats(self):
        """Update attendance statistics"""
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            # Get subject ID
            cursor.execute("SELECT subject_id FROM subjects WHERE subject_name = %s", (self.current_subject,))
            subject_result = cursor.fetchone()
            
            if not subject_result:
                return
                
            subject_id = subject_result['subject_id']
            
            # Build filter conditions for student query
            conditions = []
            params = []
            
            if self.current_year != "All Years":
                conditions.append("year = %s")
                params.append(self.current_year)
                
            if self.current_division != "All Divisions":
                conditions.append("division = %s")
                params.append(self.current_division)
                
            if self.current_subdivision != "All Subdivisions":
                conditions.append("subdivision = %s")
                params.append(self.current_subdivision)
                
            # Build student query
            student_query = "SELECT COUNT(*) as count FROM student"
            if conditions:
                student_query += " WHERE " + " AND ".join(conditions)
                
            cursor.execute(student_query, params)
            total_students = cursor.fetchone()['count']
            
            # Get present students count
            present_query = """
                SELECT COUNT(*) as count 
                FROM attendance a
                JOIN student s ON a.student_id = s.id
                WHERE a.subject_id = %s 
                AND a.attendance_date = CURDATE()
                AND a.status = 'Present'
            """
            present_params = [subject_id]
            
            # Add student filters
            if conditions:
                present_query += " AND " + " AND ".join(["s." + cond for cond in conditions])
                present_params.extend(params)
                
            cursor.execute(present_query, present_params)
            present_count = cursor.fetchone()['count']
            
            # Calculate absent and percentage
            absent_count = total_students - present_count
            attendance_pct = round((present_count / total_students * 100) if total_students > 0 else 0)
            
            # Update UI
            self.total_value.config(text=str(total_students))
            self.present_value.config(text=str(present_count))
            self.absent_value.config(text=str(absent_count))
            self.attendance_percent.config(text=f"{attendance_pct}%")
            
            # Set color for attendance percentage
            if attendance_pct >= 80:
                self.attendance_percent.config(fg="#27ae60")  # Green
            elif attendance_pct >= 60:
                self.attendance_percent.config(fg="#f39c12")  # Orange
            else:
                self.attendance_percent.config(fg="#e74c3c")  # Red
                
        except mysql.connector.Error as err:
            print(f"Error updating stats: {err}")
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()

    def update_chart(self):
        """Update attendance chart with corrected data"""
        try:
            # Clear previous chart
            self.chart.clear()
            
            # Get data directly from the labels
            try:
                present_count = int(self.present_value.cget("text"))
                absent_count = int(self.absent_value.cget("text"))
                total_count = int(self.total_value.cget("text"))
                
                print(f"Chart data - Present: {present_count}, Absent: {absent_count}, Total: {total_count}")
                
                # Verify data consistency
                if present_count + absent_count != total_count:
                    print(f"Warning: Data inconsistency - Present + Absent ({present_count + absent_count}) doesn't match Total ({total_count})")
                    # Ensure that absent is correctly calculated
                    absent_count = total_count - present_count
                
            except (ValueError, TypeError) as e:
                print(f"Error parsing attendance counts: {e}")
                present_count = 0
                absent_count = 0
            
            # Create pie chart
            if present_count > 0 or absent_count > 0:
                labels = ['Present', 'Absent']
                sizes = [present_count, absent_count]
                colors = ['#27ae60', '#e74c3c']
                explode = (0.1, 0)  # Explode present slice
                
                # Add debugging for chart data
                print(f"Generating pie chart with sizes: {sizes}")
                
                # Plot only if we have valid data
                if all(size >= 0 for size in sizes) and sum(sizes) > 0:
                    self.chart.pie(sizes, explode=explode, labels=labels, colors=colors,
                                 autopct='%1.1f%%', shadow=True, startangle=90)
                    self.chart.axis('equal')  # Equal aspect ratio ensures circular pie
                    self.chart.set_title(f'Today\'s Attendance for {self.current_subject}')
                else:
                    print("Warning: Invalid pie chart data")
                    self.chart.text(0.5, 0.5, 'Invalid Data', horizontalalignment='center',
                                  verticalalignment='center', fontsize=12)
                    self.chart.axis('off')
            else:
                self.chart.text(0.5, 0.5, 'No Data Available', horizontalalignment='center',
                              verticalalignment='center', fontsize=12)
                self.chart.axis('off')
                
            # Redraw canvas
            self.canvas.draw()
            
        except Exception as e:
            print(f"Error updating chart: {e}")
            # Try to show error in chart
            try:
                self.chart.clear()
                self.chart.text(0.5, 0.5, f'Chart Error: {str(e)}', horizontalalignment='center',
                              verticalalignment='center', fontsize=10, wrap=True)
                self.chart.axis('off')
                self.canvas.draw()
            except:
                pass

    def update_overview_stats(self):
        """Update overview statistics for all subjects"""
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            # Get total students
            cursor.execute("SELECT COUNT(*) as count FROM student")
            total_students = cursor.fetchone()['count']
            
            # Get present students for today (any subject)
            cursor.execute("""
                SELECT COUNT(DISTINCT student_id) as count 
                FROM attendance 
                WHERE attendance_date = CURDATE()
                AND status = 'Present'
            """)
            present_count = cursor.fetchone()['count']
            
            # Calculate absent and percentage
            absent_count = total_students - present_count
            attendance_pct = round((present_count / total_students * 100) if total_students > 0 else 0)
            
            # Update UI
            self.total_value.config(text=str(total_students))
            self.present_value.config(text=str(present_count))
            self.absent_value.config(text=str(absent_count))
            self.attendance_percent.config(text=f"{attendance_pct}%")
            
            # Set color for attendance percentage
            if attendance_pct >= 80:
                self.attendance_percent.config(fg="#27ae60")  # Green
            elif attendance_pct >= 60:
                self.attendance_percent.config(fg="#f39c12")  # Orange
            else:
                self.attendance_percent.config(fg="#e74c3c")  # Red
                
        except mysql.connector.Error as err:
            messagebox.showerror("Database Error", f"Error retrieving statistics: {err}")
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()

    def export_excel(self):
        """Export attendance data to Excel"""
        if not self.tree.get_children():
            messagebox.showinfo("Information", "No data to export")
            return
            
        # Ask for file location
        file = filedialog.asksaveasfilename(
            initialdir=os.getcwd(),
            title="Save Excel File",
            filetypes=(("Excel files", "*.xlsx"), ("All files", "*.*")),
            defaultextension=".xlsx"
        )
        
        if file:
            try:
                import pandas as pd
                
                # Get data from treeview
                data = []
                columns = ["ID", "Name", "Roll No", "Year", "Division", "Subdivision", "Status"]
                
                for item in self.tree.get_children():
                    values = self.tree.item(item, 'values')
                    data.append(list(values))
                
                # Create dataframe
                df = pd.DataFrame(data, columns=columns)
                
                # Export to Excel
                df.to_excel(file, index=False)
                
                messagebox.showinfo("Success", f"Data exported to {file}")
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to export data: {str(e)}")

# For testing - only run if this file is executed directly
if __name__ == "__main__":
    root = tk.Tk()
    app = AttendanceRecords(root, user_role="admin", user_id=None)  # Change to user_role="teacher", user_id=1 for testing teacher view
    root.mainloop()