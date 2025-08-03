import os
import csv
import mysql.connector
from tkinter import *
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk
from datetime import datetime

# Import centralized modules
from config import Config
from utils import ImageLoader, ErrorHandler, UIUtils
from db_manager import db_manager

# Global variable to store attendance data for CSV operations.
mydata = []

class Attendance:
    def __init__(self, root):
        self.root = root
        self.root.geometry("1530x790+0+0")
        self.root.title("Attendance Management System")

        # Use centralized database manager
        try:
            self.db_manager = db_manager
            print("Database connection established successfully.")
        except Exception as e:
            ErrorHandler.handle_error(e, "Database Connection Error")
            return

        # Variables
        self.var_atten_id = StringVar()
        self.var_atten_roll = StringVar()
        self.var_atten_name = StringVar()
        self.var_atten_dep = StringVar()
        self.var_atten_time = StringVar()
        self.var_atten_date = StringVar()
        self.var_atten_attendance = StringVar()

        # Load Background Image using centralized loader
        bg_img_photo = ImageLoader.load_background_image(Config.IMAGES["ATTENDANCE_2"], (1500, 800))
        if bg_img_photo:
            self.photoimg_bg = bg_img_photo
            bg_img = Label(self.root, image=self.photoimg_bg)
            bg_img.place(x=0, y=0, width=1530, height=800)
        else:
            # Fallback to solid color background
            bg_img = Frame(self.root, bg=Config.COLORS["LIGHT_GRAY"])
            bg_img.place(x=0, y=0, width=1530, height=800)

        # Title Label
        title_lbl = Label(bg_img, text="ATTENDANCE MANAGEMENT SYSTEM", font=("times new roman", 35, "bold"),
                          bg="white", fg="blue")
        title_lbl.place(x=20, y=135, width=1480, height=45)

        # Main Frame
        main_frame = Frame(bg_img, bd=2, bg="white")
        main_frame.place(x=20, y=185, width=1480, height=600)

        # Left Frame (Student Details)
        left_frame = LabelFrame(main_frame, bd=2, bg="white", relief=RIDGE, 
                                text="Student Details", font=("times new roman", 12, "bold"))
        left_frame.place(x=10, y=10, width=775, height=580)

        try:
            img_left_path = os.path.join("C:/Users/sahil/OneDrive/Desktop/FaceMate/attend-me-master/images/Attendance2.jpeg")

            img_left = Image.open(img_left_path).resize((760, 130), Image.LANCZOS)
            self.photoimg_left = ImageTk.PhotoImage(img_left)
            f_lbl = Label(left_frame, image=self.photoimg_left)
            f_lbl.place(x=5, y=0, width=720, height=130)
        except Exception as e:
            messagebox.showerror("Image Error", f"Error loading left frame image: {e}")
            print(f"Left frame image error: {e}")

        left_inside_frame = Frame(left_frame, bd=2, relief=RIDGE, bg="white")
        left_inside_frame.place(x=0, y=135, width=765, height=380)

        # Entry Fields
        fields = [
            ("Student ID", self.var_atten_id),
            ("Roll No", self.var_atten_roll),
            ("Name", self.var_atten_name),
            ("Department", self.var_atten_dep),
            ("Time", self.var_atten_time),
            ("Date", self.var_atten_date)
        ]
        for i, (label_text, var) in enumerate(fields):
            lbl = Label(left_inside_frame, text=label_text, font=("times new roman", 13, "bold"), bg="white")
            lbl.grid(row=i//2, column=(i % 2) * 2, padx=10, pady=5, sticky=W)
            entry = ttk.Entry(left_inside_frame, width=22, textvariable=var, font=("times new roman", 12, "bold"))
            entry.grid(row=i//2, column=(i % 2) * 2 + 1, padx=10, pady=5, sticky=W)

        # Attendance Status Dropdown
        attendanceLabel = Label(left_inside_frame, text="Attendance Status", font=("times new roman", 12, "bold"), bg="white")
        attendanceLabel.grid(row=3, column=0, padx=10, pady=5, sticky=W)
        self.atten_status = ttk.Combobox(left_inside_frame, width=20, textvariable=self.var_atten_attendance, 
                                         font=("times new roman", 12, "bold"), state="readonly")
        self.atten_status["values"] = Config.ATTENDANCE_STATUS
        self.atten_status.grid(row=3, column=1, padx=10, pady=5, sticky=W)
        self.atten_status.current(0)

        # Button Frame for Actions
        btn_frame = Frame(left_inside_frame, bg="white")
        btn_frame.grid(row=4, column=0, columnspan=4, pady=10)
        
        update_btn = Button(btn_frame, text="Update Attendance", command=self.update_data, font=("times new roman", 12, "bold"), bg="blue", fg="white", width=18)
        update_btn.grid(row=0, column=0, padx=10, pady=5)
        
        reset_btn = Button(btn_frame, text="Reset", command=self.reset_data, font=("times new roman", 12, "bold"), bg="green", fg="white", width=10)
        reset_btn.grid(row=0, column=1, padx=10, pady=5)
        
        export_btn = Button(btn_frame, text="Export CSV", command=self.export_csv, font=("times new roman", 12, "bold"), bg="orange", fg="white", width=10)
        export_btn.grid(row=0, column=2, padx=10, pady=5)
        
        import_btn = Button(btn_frame, text="Import CSV", command=self.import_csv, font=("times new roman", 12, "bold"), bg="purple", fg="white", width=10)
        import_btn.grid(row=0, column=3, padx=10, pady=5)
        
        # Right Frame (Attendance Table)
        right_frame = LabelFrame(main_frame, bd=2, bg="white", relief=RIDGE, 
                                 text="Attendance Details", font=("times new roman", 12, "bold"))
        right_frame.place(x=805, y=10, width=660, height=580)

        table_frame = Frame(right_frame, bd=2, relief=RIDGE, bg="white")
        table_frame.place(x=5, y=5, width=645, height=540)

        scroll_x = ttk.Scrollbar(table_frame, orient=HORIZONTAL)
        scroll_y = ttk.Scrollbar(table_frame, orient=VERTICAL)

        # Note: the Treeview shows 7 columns where the last three are defaults (time, date, attendance)
        self.AttendanceReportTable = ttk.Treeview(table_frame, 
                                                  columns=("id", "roll", "name", "department", "time", "date", "attendance"),
                                                  show="headings", 
                                                  xscrollcommand=scroll_x.set, 
                                                  yscrollcommand=scroll_y.set)
        scroll_x.pack(side=BOTTOM, fill=X)
        scroll_y.pack(side=RIGHT, fill=Y)
        scroll_x.config(command=self.AttendanceReportTable.xview)
        scroll_y.config(command=self.AttendanceReportTable.yview)

        for col in ("id", "roll", "name", "department", "time", "date", "attendance"):
            self.AttendanceReportTable.heading(col, text=col.capitalize())
            self.AttendanceReportTable.column(col, width=100)
        
        self.AttendanceReportTable.pack(fill=BOTH, expand=1)
        self.AttendanceReportTable.bind("<ButtonRelease-1>", self.get_cursor)

        self.fetch_from_database()

    def fetch_from_database(self):
        """Fetch student records from the student table using only the columns that exist."""
        try:
            # Since your student table only has id, roll_no, name, and course (department),
            # we only query those columns.
            self.cursor.execute("SELECT id, roll_no, name, course FROM student")
            rows = self.cursor.fetchall()
            self.AttendanceReportTable.delete(*self.AttendanceReportTable.get_children())
            for row in rows:
                # Append default empty time and date and "Not Marked" for attendance.
                self.AttendanceReportTable.insert("", END, values=row + ("", "", "Not Marked"))
            print("Student data fetched from database.")
        except Exception as e:
            messagebox.showerror("Error", f"Error fetching data: {e}", parent=self.root)
            print(f"Error fetching data: {e}")

    def get_cursor(self, event):
        """Populate the entry fields with the selected row from the table."""
        cursor_focus = self.AttendanceReportTable.focus()
        content = self.AttendanceReportTable.item(cursor_focus)
        data = content["values"]
        if data:
            self.var_atten_id.set(data[0])
            self.var_atten_roll.set(data[1])
            self.var_atten_name.set(data[2])
            self.var_atten_dep.set(data[3])
            self.var_atten_time.set(data[4])
            self.var_atten_date.set(data[5])
            self.var_atten_attendance.set(data[6])
            if data[6] in self.atten_status["values"]:
                self.atten_status.set(data[6])
            else:
                self.atten_status.set("Status")
            print("Row selected:", data)

    def reset_data(self):
        """Clear all input fields."""
        self.var_atten_id.set("")
        self.var_atten_roll.set("")
        self.var_atten_name.set("")
        self.var_atten_dep.set("")
        self.var_atten_time.set("")
        self.var_atten_date.set("")
        self.var_atten_attendance.set("Status")
        self.atten_status.current(0)
        print("Fields reset.")

    def update_data(self):
        """
        Update the attendance information in the UI.
        Note: Since the database table does not have time, date, or attendance columns, 
        this update will only reflect on the UI table.
        """
        if self.var_atten_id.get() == "":
            messagebox.showerror("Error", "Please select a record to update.", parent=self.root)
            return
        try:
            # Get current time and date for display (if needed)
            current_time = datetime.now().strftime("%H:%M:%S")
            current_date = datetime.now().strftime("%Y-%m-%d")
            selected_item = self.AttendanceReportTable.focus()
            if selected_item:
                updated_values = (self.var_atten_id.get(), 
                                  self.var_atten_roll.get(), 
                                  self.var_atten_name.get(), 
                                  self.var_atten_dep.get(), 
                                  current_time, 
                                  current_date, 
                                  self.var_atten_attendance.get())
                self.AttendanceReportTable.item(selected_item, values=updated_values)
                messagebox.showinfo("Update", "Attendance updated successfully on UI.", parent=self.root)
                print("Data updated on UI for ID:", self.var_atten_id.get())
            else:
                messagebox.showerror("Error", "No record selected.", parent=self.root)
        except Exception as e:
            messagebox.showerror("Error", f"Error updating data: {e}", parent=self.root)
            print(f"Error updating data: {e}")

    def export_csv(self):
        """Export the table data to a CSV file."""
        try:
            file_path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV File", "*.csv")])
            if file_path:
                with open(file_path, mode="w", newline="") as f:
                    csv_writer = csv.writer(f)
                    csv_writer.writerow(["ID", "Roll", "Name", "course", "Time", "Date", "Attendance"])
                    for row_id in self.AttendanceReportTable.get_children():
                        row = self.AttendanceReportTable.item(row_id, "values")
                        csv_writer.writerow(row)
                messagebox.showinfo("Export CSV", "Data exported successfully.", parent=self.root)
                print("Data exported to CSV:", file_path)
        except Exception as e:
            messagebox.showerror("Error", f"Error exporting data: {e}", parent=self.root)
            print(f"Error exporting CSV: {e}")

    def import_csv(self):
        """Import CSV data and update the UI table."""
        global mydata
        try:
            file_path = filedialog.askopenfilename(filetypes=[("CSV File", "*.csv")])
            if file_path:
                mydata.clear()
                with open(file_path, mode="r", newline="") as f:
                    csv_reader = csv.reader(f)
                    header = next(csv_reader)  # Skip header
                    for row in csv_reader:
                        mydata.append(row)
                self.AttendanceReportTable.delete(*self.AttendanceReportTable.get_children())
                for row in mydata:
                    self.AttendanceReportTable.insert("", END, values=row)
                messagebox.showinfo("Import CSV", "Data imported successfully.", parent=self.root)
                print("Data imported from CSV:", file_path)
        except Exception as e:
            messagebox.showerror("Error", f"Error importing data: {e}", parent=self.root)
            print(f"Error importing CSV: {e}")

if __name__ == "__main__":
    root = Tk()
    app = Attendance(root)
    root.mainloop()
