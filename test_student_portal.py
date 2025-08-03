"""
Test file for the updated StudentPortal with attendance display.
This demonstrates how to use the student portal for both students and teachers.
"""

import tkinter as tk
from student_portal import StudentPortal

def test_student_portal():
    """Test the student portal with different user roles."""
    
    print("Testing Student Portal...")
    
    # Test as a student (user_id=1 should be a valid student ID in your database)
    print("1. Testing Student View...")
    root1 = tk.Tk()
    student_app = StudentPortal(root1, user_role="student", user_id=1)
    
    # Test as a teacher (user_id=1 should be a valid teacher ID in your database)
    print("2. Testing Teacher View...")
    root2 = tk.Tk()
    teacher_app = StudentPortal(root2, user_role="teacher", user_id=1)
    
    # Position windows side by side for comparison
    root1.geometry("700x600+50+50")
    root2.geometry("700x600+800+50")
    
    print("Student Portal test completed. Check both windows.")
    print("Student window shows: My Attendance, Assignments, Results")
    print("Teacher window shows: Assignments (management), Results (management)")
    
    root1.mainloop()

if __name__ == "__main__":
    test_student_portal()
