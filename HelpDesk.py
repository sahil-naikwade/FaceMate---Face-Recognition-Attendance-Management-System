# HelpDesk.py
from tkinter import *
from tkinter import ttk

class HelpDesk:
    def __init__(self, root):
        self.root = root
        self.root.title("Help Desk")
        self.root.geometry("800x600")
        
        # Theme colors and fonts (consistent with main system)
        self.NAVY_BLUE = "#001f3f"
        self.WHITE = "#ffffff"
        self.FONT_HEADER = ("Helvetica", 24, "bold")
        self.FONT_BUTTON = ("Helvetica", 12)
        
        self.setup_ui()

    def setup_ui(self):
        # Main frame
        main_frame = Frame(self.root, bg=self.WHITE)
        main_frame.pack(fill=BOTH, expand=True, padx=20, pady=20)
        
        # Title
        title = Label(main_frame, text="Help Desk", 
                     font=self.FONT_HEADER, bg=self.WHITE, fg=self.NAVY_BLUE)
        title.pack(pady=20)
        
        # Contact information
        contacts = [
            ("IT Support", "sahiln852004@gmail.com", "9152498313"),
            
        ]
        
        for dept, email, phone in contacts:
            frame = Frame(main_frame, bg=self.WHITE, bd=2, relief=GROOVE)
            frame.pack(fill=X, pady=5, padx=10)
            
            Label(frame, text=dept, font=self.FONT_BUTTON, 
                 bg=self.WHITE).pack(anchor=W)
            Label(frame, text=f"Email: {email}", 
                 bg=self.WHITE).pack(anchor=W)
            Label(frame, text=f"Phone: {phone}", 
                 bg=self.WHITE).pack(anchor=W)
        
        # FAQ section
        faq_frame = Frame(main_frame, bg=self.WHITE)
        faq_frame.pack(fill=BOTH, expand=True, pady=20)
        
        Label(faq_frame, text="Frequently Asked Questions", 
             font=("Helvetica", 16, "bold"), bg=self.WHITE).pack(anchor=W)
        
        faqs = [
            ("How to reset password?", "Contact IT Support with your user ID"),
            ("System requirements?", "Windows 10/11 or macOS 11"),
            ("Attendance not working?", "Ensure camera permissions are enabled")
        ]
        
        for question, answer in faqs:
            frame = Frame(faq_frame, bg=self.WHITE, bd=1, relief=GROOVE, padx=10, pady=10)
            frame.pack(fill=X, pady=5)
            
            Label(frame, text=question, font=("Helvetica", 12, "bold"), 
                 bg=self.WHITE).pack(anchor=W)
            Label(frame, text=answer, bg=self.WHITE).pack(anchor=W)