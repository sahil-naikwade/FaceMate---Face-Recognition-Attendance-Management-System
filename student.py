from tkinter import *
from tkinter import ttk, messagebox, filedialog
from PIL import Image, ImageTk
import mysql.connector
import csv
import os

# Import centralized modules
from config import Config
from utils import ImageLoader, ErrorHandler, UIUtils, ValidationUtils
from db_manager import db_manager

class Student:
    def __init__(self, root):
        self.root = root
        self.root.geometry("1530x790+0+0")
        self.root.title("Student Management System")

        # =============== Variables ===============
        self.var_std_id = StringVar()
        self.var_std_name = StringVar()
        self.var_age = StringVar()
        self.var_roll = StringVar()
        self.var_course = StringVar()
        self.var_year = StringVar()
        self.var_division = StringVar()
        self.var_subdivision = StringVar()
        self.student_data = []

        # =============== UI Components ===============
        # Background Image using centralized loading
        bg_img = ImageLoader.load_background_image(Config.IMAGES["BACKGROUND_2"])
        if bg_img:
            self.photoimg_bg = bg_img
            bg = Label(self.root, image=self.photoimg_bg)
            bg.place(x=0, y=0, width=1530, height=790)
        else:
            # Fallback to solid color background
            bg = Frame(self.root, bg=Config.COLORS["LIGHT_GRAY"])
            bg.place(x=0, y=0, width=1530, height=790)

        # Title Label
        title_lbl = Label(self.root, text="Student Management System", font=("times new roman", 35, "bold"),
                          bg="black", fg="white")
        title_lbl.place(x=0, y=0, width=1530, height=50)

        # Main Frame
        main_frame = Frame(self.root, bd=2, bg="white")
        main_frame.place(x=20, y=70, width=1480, height=700)

        # Left Frame: Form for Student Details
        left_frame = LabelFrame(main_frame, bd=2, bg="white", relief=RIDGE, 
                                text="Student Details", font=("times new roman", 12, "bold"))
        left_frame.place(x=10, y=10, width=720, height=680)

        # Create Labels and Entry Fields
        lbl_name = Label(left_frame, text="Student Name", font=("times new roman", 12, "bold"), bg="white")
        lbl_name.grid(row=0, column=0, padx=10, pady=5, sticky=W)
        txt_name = ttk.Entry(left_frame, textvariable=self.var_std_name, font=("times new roman", 12), width=22)
        txt_name.grid(row=0, column=1, padx=10, pady=5, sticky=W)

        lbl_age = Label(left_frame, text="Age", font=("times new roman", 12, "bold"), bg="white")
        lbl_age.grid(row=1, column=0, padx=10, pady=5, sticky=W)
        txt_age = ttk.Entry(left_frame, textvariable=self.var_age, font=("times new roman", 12), width=22)
        txt_age.grid(row=1, column=1, padx=10, pady=5, sticky=W)

        lbl_roll = Label(left_frame, text="Roll No", font=("times new roman", 12, "bold"), bg="white")
        lbl_roll.grid(row=2, column=0, padx=10, pady=5, sticky=W)
        txt_roll = ttk.Entry(left_frame, textvariable=self.var_roll, font=("times new roman", 12), width=22)
        txt_roll.grid(row=2, column=1, padx=10, pady=5, sticky=W)

        lbl_course = Label(left_frame, text="Course", font=("times new roman", 12, "bold"), bg="white")
        lbl_course.grid(row=3, column=0, padx=10, pady=5, sticky=W)
        combo_course = ttk.Combobox(left_frame, textvariable=self.var_course, font=("times new roman", 12),
                                    state="readonly", width=20)
        combo_course["values"] = Config.COURSES
        combo_course.current(0)
        combo_course.grid(row=3, column=1, padx=10, pady=5, sticky=W)

        lbl_year = Label(left_frame, text="Year", font=("times new roman", 12, "bold"), bg="white")
        lbl_year.grid(row=4, column=0, padx=10, pady=5, sticky=W)
        combo_year = ttk.Combobox(left_frame, textvariable=self.var_year, font=("times new roman", 12),
                                  state="readonly", width=20)
        combo_year["values"] = Config.YEARS
        combo_year.current(0)
        combo_year.grid(row=4, column=1, padx=10, pady=5, sticky=W)

        # Division and Subdivision
        lbl_division = Label(left_frame, text="Division", font=("times new roman", 12, "bold"), bg="white")
        lbl_division.grid(row=5, column=0, padx=10, pady=5, sticky=W)
        self.combo_division = ttk.Combobox(left_frame, textvariable=self.var_division, font=("times new roman", 12),
                                     state="readonly", width=20)
        self.combo_division.grid(row=5, column=1, padx=10, pady=5, sticky=W)
        self.combo_division.bind("<<ComboboxSelected>>", self.update_subdivisions)

        lbl_subdivision = Label(left_frame, text="Subdivision", font=("times new roman", 12, "bold"), bg="white")
        lbl_subdivision.grid(row=6, column=0, padx=10, pady=5, sticky=W)
        self.combo_subdivision = ttk.Combobox(left_frame, textvariable=self.var_subdivision, font=("times new roman", 12),
                                        state="readonly", width=20)
        self.combo_subdivision.grid(row=6, column=1, padx=10, pady=5, sticky=W)

        # Button Frame
        btn_frame = Frame(left_frame, bd=2, relief=RIDGE, bg="white")
        btn_frame.place(x=0, y=350, width=710, height=50)

        btn_save = Button(btn_frame, text="Save", command=self.save_student, font=("times new roman", 12, "bold"),
                          bg="green", fg="white", width=12)
        btn_save.grid(row=0, column=0, padx=5, pady=5)

        btn_update = Button(btn_frame, text="Update", command=self.update_student, font=("times new roman", 12, "bold"),
                            bg="blue", fg="white", width=12)
        btn_update.grid(row=0, column=1, padx=5, pady=5)

        btn_delete = Button(btn_frame, text="Delete", command=self.delete_student, font=("times new roman", 12, "bold"),
                            bg="red", fg="white", width=12)
        btn_delete.grid(row=0, column=2, padx=5, pady=5)

        btn_reset = Button(btn_frame, text="Reset", command=self.reset_form, font=("times new roman", 12, "bold"),
                           bg="orange", fg="white", width=12)
        btn_reset.grid(row=0, column=3, padx=5, pady=5)

        btn_import = Button(btn_frame, text="Import CSV", command=self.importCsv, font=("times new roman", 12, "bold"),
                            bg="purple", fg="white", width=12)
        btn_import.grid(row=0, column=4, padx=5, pady=5)

        btn_export = Button(btn_frame, text="Export CSV", command=self.exportCsv, font=("times new roman", 12, "bold"),
                            bg="purple", fg="white", width=12)
        btn_export.grid(row=0, column=5, padx=5, pady=5)

        # Right Frame: Student Records Table
        right_frame = LabelFrame(main_frame, bd=2, bg="white", relief=RIDGE, 
                                 text="Student Records", font=("times new roman", 12, "bold"))
        right_frame.place(x=740, y=10, width=720, height=680)

        table_frame = Frame(right_frame, bd=2, relief=RIDGE, bg="white")
        table_frame.place(x=5, y=5, width=705, height=640)

        scroll_x = ttk.Scrollbar(table_frame, orient=HORIZONTAL)
        scroll_y = ttk.Scrollbar(table_frame, orient=VERTICAL)

        # Updated Treeview with row numbers and hidden ID column
        self.student_table = ttk.Treeview(table_frame,
                                          columns=("row_num", "id", "Name", "Roll", "Course", "Year", "Division", "Subdivision"),
                                          xscrollcommand=scroll_x.set,
                                          yscrollcommand=scroll_y.set)
        scroll_x.pack(side=BOTTOM, fill=X)
        scroll_y.pack(side=RIGHT, fill=Y)
        scroll_x.config(command=self.student_table.xview)
        scroll_y.config(command=self.student_table.yview)

        # Configure columns
        self.student_table.heading("row_num", text="#")
        self.student_table.column("row_num", width=40, anchor=CENTER)
        self.student_table.heading("id", text="ID")
        self.student_table.column("id", width=0, stretch=NO)  # Hide the ID column
        
        # Configure other columns
        for col in ("Name", "Roll", "Course", "Year", "Division", "Subdivision"):
            self.student_table.heading(col, text=col)
            self.student_table.column(col, width=100)
        
        self.student_table["show"] = "headings"
        self.student_table.pack(fill=BOTH, expand=1)
        self.student_table.bind("<ButtonRelease-1>", self.get_cursor)

        # Load divisions and student records
        self.load_divisions()
        self.fetch_students()

    def load_divisions(self):
        """Load all divisions from the database using centralized DB manager"""
        try:
            divisions = db_manager.get_all_divisions()
            division_list = ["Select Division"] + divisions
            self.combo_division['values'] = division_list
            self.combo_division.current(0)
        except Exception as e:
            ErrorHandler.handle_error(e, "Division Loading Error")

    def update_subdivisions(self, event=None):
        """Update subdivisions based on the selected division using centralized DB manager"""
        selected_division = self.var_division.get()
        if selected_division == "Select Division":
            self.combo_subdivision['values'] = ["Select Subdivision"]
            self.combo_subdivision.current(0)
            return
            
        try:
            subdivisions = db_manager.get_subdivisions_by_division(selected_division)
            subdivision_list = ["Select Subdivision"] + subdivisions
            self.combo_subdivision['values'] = subdivision_list
            self.combo_subdivision.current(0)
        except Exception as e:
            ErrorHandler.handle_error(e, "Subdivision Loading Error")

    def save_student(self):
        if self.var_std_name.get() == "" or self.var_roll.get() == "":
            messagebox.showerror("Error", "Student Name and Roll are required!")
        elif self.var_division.get() == "Select Division" or self.var_subdivision.get() == "Select Subdivision":
            messagebox.showerror("Error", "Please select Division and Subdivision!")
        else:
            try:
                conn = mysql.connector.connect(
                    host="localhost", user="root", password="Sahil@2004", database="face_recognizer"
                )
                cursor = conn.cursor()
                sql = """INSERT INTO student (name, age, roll_no, course, year, division, subdivision) 
                         VALUES (%s, %s, %s, %s, %s, %s, %s)"""
                values = (
                    self.var_std_name.get(),
                    self.var_age.get(),
                    self.var_roll.get(),
                    self.var_course.get(),
                    self.var_year.get(),
                    self.var_division.get(),
                    self.var_subdivision.get()
                )
                cursor.execute(sql, values)
                conn.commit()
                conn.close()
                self.fetch_students()
                messagebox.showinfo("Success", "Student details saved successfully!")
            except Exception as e:
                messagebox.showerror("Error", f"Database Error: {str(e)}")

    def fetch_students(self):
        try:
            conn = mysql.connector.connect(
                host="localhost", user="root", password="Sahil@2004", database="face_recognizer"
            )
            cursor = conn.cursor()
            cursor.execute("SELECT id, name, roll_no, course, year, division, subdivision FROM student")
            rows = cursor.fetchall()
            if rows:
                self.student_table.delete(*self.student_table.get_children())
                for i, row in enumerate(rows, start=1):
                    # Insert with row number first, then actual data
                    self.student_table.insert("", END, values=(i,) + row)
            conn.close()
        except Exception as e:
            messagebox.showerror("Error", f"Database Error: {str(e)}")

    def get_cursor(self, event=""):
        cursor_row = self.student_table.focus()
        content = self.student_table.item(cursor_row)
        row = content["values"]
        if row:
            # row[0] is the row number, row[1] is the actual ID
            self.var_std_id.set(row[1])  # Actual ID from database
            self.var_std_name.set(row[2])
            self.var_roll.set(row[3])
            self.var_course.set(row[4])
            self.var_year.set(row[5])
            self.var_division.set(row[6])
            self.var_subdivision.set(row[7])

    def update_student(self):
        if self.var_std_id.get() == "":
            messagebox.showerror("Error", "Please select a student record to update.")
        elif self.var_division.get() == "Select Division" or self.var_subdivision.get() == "Select Subdivision":
            messagebox.showerror("Error", "Please select Division and Subdivision!")
        else:
            try:
                conn = mysql.connector.connect(
                    host="localhost", user="root", password="Sahil@2004", database="face_recognizer"
                )
                cursor = conn.cursor()
                sql = """UPDATE student SET name=%s, age=%s, roll_no=%s, course=%s, year=%s, 
                         division=%s, subdivision=%s WHERE id=%s"""
                values = (
                    self.var_std_name.get(),
                    self.var_age.get(),
                    self.var_roll.get(),
                    self.var_course.get(),
                    self.var_year.get(),
                    self.var_division.get(),
                    self.var_subdivision.get(),
                    self.var_std_id.get()
                )
                cursor.execute(sql, values)
                conn.commit()
                conn.close()
                self.fetch_students()
                messagebox.showinfo("Success", "Student record updated successfully!")
            except Exception as e:
                messagebox.showerror("Error", f"Database Error: {str(e)}")

    def delete_student(self):
        if self.var_std_id.get() == "":
            messagebox.showerror("Error", "Please select a student record to delete.")
        else:
            try:
                confirm = messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this record?")
                if confirm:
                    conn = mysql.connector.connect(
                        host="localhost", user="root", password="Sahil@2004", database="face_recognizer"
                    )
                    cursor = conn.cursor()
                    sql = "DELETE FROM student WHERE id=%s"
                    value = (self.var_std_id.get(),)
                    cursor.execute(sql, value)
                    conn.commit()
                    conn.close()
                    self.fetch_students()
                    messagebox.showinfo("Success", "Student record deleted successfully!")
            except Exception as e:
                messagebox.showerror("Error", f"Database Error: {str(e)}")

    def reset_form(self):
        for var in [self.var_std_id, self.var_std_name, self.var_age, self.var_roll, 
                   self.var_course, self.var_year, self.var_division, self.var_subdivision]:
            var.set("")
        self.combo_division.current(0)
        self.combo_subdivision['values'] = ["Select Subdivision"]
        self.combo_subdivision.current(0)

    def importCsv(self):
        fln = filedialog.askopenfilename(initialdir=os.getcwd(), title="Open CSV", 
                                         filetypes=(("CSV File", "*.csv"), ("All File", "*.*")))
        if fln:
            with open(fln, newline="") as myfile:
                csvreader = csv.reader(myfile, delimiter=",")
                self.student_data = []
                for row in csvreader:
                    self.student_data.append(row)
            
            try:
                if len(self.student_data) > 1:
                    conn = mysql.connector.connect(
                        host="localhost", user="root", password="Sahil@2004", database="face_recognizer"
                    )
                    cursor = conn.cursor()
                    
                    self.student_table.delete(*self.student_table.get_children())
                    
                    for i in range(1, len(self.student_data)):
                        row = self.student_data[i]
                        if len(row) >= 6:  # Adjusted for the columns we expect
                            self.student_table.insert("", END, values=(i,) + [""] + row[:6])  # Add row number and empty ID
                    
                    conn.close()
                    messagebox.showinfo("Success", "CSV data imported successfully!")
            except Exception as e:
                messagebox.showerror("Error", f"Error importing CSV: {str(e)}")

    def exportCsv(self):
        try:
            if len(self.student_table.get_children()) < 1:
                messagebox.showerror("Error", "No data available to export!")
                return
                
            fln = filedialog.asksaveasfilename(initialdir=os.getcwd(), title="Save CSV", 
                                              filetypes=(("CSV File", "*.csv"), ("All File", "*.*")), 
                                              defaultextension=".csv")
            if fln:
                with open(fln, mode="w", newline="") as myfile:
                    csvwriter = csv.writer(myfile, delimiter=",")
                    # Write headers (skip the hidden ID column)
                    csvwriter.writerow(["#", "Name", "Roll", "Course", "Year", "Division", "Subdivision"])
                    
                    # Get all rows (skip the hidden ID column - row[1])
                    for i in self.student_table.get_children():
                        row = self.student_table.item(i, "values")
                        csvwriter.writerow([row[0]] + row[2:])  # Skip the ID column
                        
                messagebox.showinfo("Success", f"Data exported to {os.path.basename(fln)} successfully!")
        except Exception as e:
            messagebox.showerror("Error", f"Error exporting CSV: {str(e)}")

if __name__ == "__main__":
    root = Tk()
    obj = Student(root)
    root.mainloop()