import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import mysql.connector
import bcrypt
import os
import random
import string
import re
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from PIL import Image, ImageTk
import io

class ProfileManager:
    def __init__(self, root, db_config, student_id):
        self.root = root
        self.db_config = db_config
        self.student_id = student_id
        self.root.title("Student Profile Manager")
        self.root.geometry("800x600")
        self.root.configure(bg="white")
        
        # Store profile image
        self.profile_image = None
        self.profile_image_data = None
        
        # OTP for verification
        self.otp = None
        self.verified_email = None
        
        # Load student data
        self.student_data = self.get_student_data()
        
        # Create tables if needed
        self.check_tables()
        
        # Setup UI
        self.setup_ui()
        
    def check_tables(self):
        """Check and create required tables"""
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor()
            
            # Create student_profiles table if doesn't exist
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS student_profiles (
                    id INT PRIMARY KEY AUTO_INCREMENT,
                    student_id INT NOT NULL,
                    email VARCHAR(255),
                    profile_image LONGBLOB,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    FOREIGN KEY (student_id) REFERENCES student(id) ON DELETE CASCADE
                )
            """)
            
            conn.commit()
        except mysql.connector.Error as err:
            print(f"Error checking tables: {err}")
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()
    
    def get_student_data(self):
        """Get student data including profile if exists"""
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            # Get basic student info
            cursor.execute("""
                SELECT s.name, s.roll_no, 
                       CONCAT(d.division, '-', d.subdivision) as division,
                       y.year_name
                FROM student s
                LEFT JOIN divisions d ON s.division_id = d.id
                LEFT JOIN years y ON s.year_id = y.id
                WHERE s.id = %s
            """, (self.student_id,))
            
            student = cursor.fetchone()
            
            if student:
                # Get profile data
                cursor.execute("""
                    SELECT email, profile_image
                    FROM student_profiles
                    WHERE student_id = %s
                """, (self.student_id,))
                
                profile = cursor.fetchone()
                
                if profile:
                    student.update(profile)
            
            return student
        except mysql.connector.Error as err:
            print(f"Error getting student data: {err}")
            return None
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()
    
    def setup_ui(self):
        """Set up the profile manager UI"""
        # Main frame
        main_frame = tk.Frame(self.root, bg="white")
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Title
        title_label = tk.Label(main_frame, text="Student Profile Manager", 
                             font=("Arial", 24, "bold"), 
                             bg="white", fg="#1e3d6b")
        title_label.pack(pady=10)
        
        # Student info frame
        info_frame = tk.Frame(main_frame, bg="white")
        info_frame.pack(fill="x", pady=10)
        
        # Display student info
        if self.student_data:
            student_info = f"Name: {self.student_data['name']}   |   Roll No: {self.student_data['roll_no']}   |   Division: {self.student_data['division']}   |   Year: {self.student_data['year_name']}"
            info_label = tk.Label(info_frame, text=student_info, 
                                font=("Arial", 12), 
                                bg="white", fg="#333333")
            info_label.pack(pady=5)
        
        # Content frame with two columns
        content_frame = tk.Frame(main_frame, bg="white")
        content_frame.pack(fill="both", expand=True, pady=10)
        
        # Left column for profile image
        left_col = tk.Frame(content_frame, bg="white", width=300)
        left_col.pack(side="left", fill="both", padx=10)
        
        # Right column for profile info
        right_col = tk.Frame(content_frame, bg="white")
        right_col.pack(side="right", fill="both", expand=True, padx=10)
        
        # Profile image section
        img_frame = tk.Frame(left_col, bg="white", bd=1, relief="groove", width=250, height=250)
        img_frame.pack(pady=20)
        img_frame.pack_propagate(False)  # Prevent frame from resizing to contents
        
        # Default profile image or load existing
        if self.student_data and self.student_data.get('profile_image'):
            try:
                # Convert binary data to image
                image_data = self.student_data['profile_image']
                image = Image.open(io.BytesIO(image_data))
                image = image.resize((200, 200), Image.LANCZOS)
                self.profile_image = ImageTk.PhotoImage(image)
                self.profile_image_data = image_data
            except Exception as e:
                print(f"Error loading profile image: {e}")
                self.setup_default_image()
        else:
            self.setup_default_image()
        
        # Display profile image
        self.img_label = tk.Label(img_frame, image=self.profile_image, bg="white")
        self.img_label.place(relx=0.5, rely=0.5, anchor="center")
        
        # Image upload button
        upload_btn = tk.Button(left_col, text="Change Profile Picture", 
                             command=self.upload_profile_picture,
                             bg="#1e3d6b", fg="white",
                             font=("Arial", 10))
        upload_btn.pack(pady=10)
        
        # Email section
        email_frame = tk.LabelFrame(right_col, text="Email Settings", 
                                   bg="white", font=("Arial", 12, "bold"))
        email_frame.pack(fill="x", pady=10, padx=10)
        
        tk.Label(email_frame, text="Email Address:", bg="white").grid(row=0, column=0, sticky="w", pady=5)
        
        email_value = ""
        if self.student_data and self.student_data.get('email'):
            email_value = self.student_data['email']
        
        self.email_entry = tk.Entry(email_frame, width=30)
        self.email_entry.insert(0, email_value)
        self.email_entry.grid(row=0, column=1, pady=5, padx=5)
        
        verify_btn = tk.Button(email_frame, text="Verify Email", 
                             command=self.verify_email,
                             bg="#4CAF50", fg="white")
        verify_btn.grid(row=0, column=2, padx=5)
        
        # OTP verification section (hidden initially)
        self.otp_frame = tk.Frame(email_frame, bg="white")
        self.otp_frame.grid(row=1, column=0, columnspan=3, pady=5, sticky="w")
        self.otp_frame.grid_remove()  # Hide initially
        
        tk.Label(self.otp_frame, text="Enter OTP:", bg="white").grid(row=0, column=0, sticky="w", padx=5)
        self.otp_entry = tk.Entry(self.otp_frame, width=10)
        self.otp_entry.grid(row=0, column=1, padx=5)
        
        verify_otp_btn = tk.Button(self.otp_frame, text="Verify", 
                                 command=self.verify_otp,
                                 bg="#2196F3", fg="white")
        verify_otp_btn.grid(row=0, column=2, padx=5)
        
        # Password section
        pwd_frame = tk.LabelFrame(right_col, text="Change Password", 
                                bg="white", font=("Arial", 12, "bold"))
        pwd_frame.pack(fill="x", pady=10, padx=10)
        
        tk.Label(pwd_frame, text="Current Password:", bg="white").grid(row=0, column=0, sticky="w", pady=5)
        self.current_pwd_entry = tk.Entry(pwd_frame, show="•", width=20)
        self.current_pwd_entry.grid(row=0, column=1, pady=5, padx=5, sticky="w")
        
        tk.Label(pwd_frame, text="New Password:", bg="white").grid(row=1, column=0, sticky="w", pady=5)
        self.new_pwd_entry = tk.Entry(pwd_frame, show="•", width=20)
        self.new_pwd_entry.grid(row=1, column=1, pady=5, padx=5, sticky="w")
        
        tk.Label(pwd_frame, text="Confirm Password:", bg="white").grid(row=2, column=0, sticky="w", pady=5)
        self.confirm_pwd_entry = tk.Entry(pwd_frame, show="•", width=20)
        self.confirm_pwd_entry.grid(row=2, column=1, pady=5, padx=5, sticky="w")
        
        change_pwd_btn = tk.Button(pwd_frame, text="Change Password", 
                                 command=self.change_password,
                                 bg="#FF9800", fg="white")
        change_pwd_btn.grid(row=3, column=0, columnspan=2, pady=10)
        
        # Buttons frame
        btn_frame = tk.Frame(main_frame, bg="white")
        btn_frame.pack(pady=20)
        
        save_btn = tk.Button(btn_frame, text="Save Changes", 
                           command=self.save_profile,
                           bg="#4CAF50", fg="white",
                           font=("Arial", 12),
                           padx=20, pady=5)
        save_btn.pack(side="left", padx=10)
        
        cancel_btn = tk.Button(btn_frame, text="Cancel", 
                             command=self.root.destroy,
                             bg="#f44336", fg="white",
                             font=("Arial", 12),
                             padx=20, pady=5)
        cancel_btn.pack(side="left", padx=10)
    
    def setup_default_image(self):
        """Setup default profile image"""
        try:
            # Try to load default profile image
            script_dir = os.path.dirname(os.path.abspath(__file__))
            default_img_path = os.path.join(script_dir, "images", "default_profile.png")
            
            if os.path.exists(default_img_path):
                image = Image.open(default_img_path)
            else:
                # Create a blank image with initials if default image not found
                if self.student_data and self.student_data.get('name'):
                    initials = self.get_initials(self.student_data['name'])
                else:
                    initials = "S"
                
                # Create image with initials
                image = self.create_initial_image(initials)
                
            image = image.resize((200, 200), Image.LANCZOS)
            self.profile_image = ImageTk.PhotoImage(image)
            
            # Convert to binary for later storage
            img_byte_arr = io.BytesIO()
            image.save(img_byte_arr, format='PNG')
            self.profile_image_data = img_byte_arr.getvalue()
            
        except Exception as e:
            print(f"Error setting up default image: {e}")
            # Create a fallback label
            self.profile_image = None
    
    def get_initials(self, name):
        """Get initials from name"""
        words = name.split()
        initials = ""
        for word in words:
            if word:
                initials += word[0].upper()
        return initials[:2]  # Return up to 2 initials
    
    def create_initial_image(self, initials):
        """Create an image with initials"""
        from PIL import Image, ImageDraw, ImageFont
        
        # Create a blank image with blue background
        img = Image.new('RGB', (200, 200), color="#1e3d6b")
        draw = ImageDraw.Draw(img)
        
        try:
            # Try to load a font
            font_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 
                                   "fonts", "arial.ttf")
            if os.path.exists(font_path):
                font = ImageFont.truetype(font_path, 80)
            else:
                # Use default font
                font = ImageFont.load_default()
        except Exception:
            font = ImageFont.load_default()
        
        # Draw the initials in the center
        w, h = draw.textsize(initials, font=font)
        draw.text(((200-w)/2, (200-h)/2), initials, fill="white", font=font)
        
        return img
    
    def upload_profile_picture(self):
        """Handle profile picture upload"""
        file_path = filedialog.askopenfilename(
            title="Select Profile Picture",
            filetypes=[("Image files", "*.jpg *.jpeg *.png")]
        )
        
        if file_path:
            try:
                # Open and resize image
                image = Image.open(file_path)
                image = image.resize((200, 200), Image.LANCZOS)
                
                # Update displayed image
                self.profile_image = ImageTk.PhotoImage(image)
                self.img_label.config(image=self.profile_image)
                
                # Save image data for database
                img_byte_arr = io.BytesIO()
                image.save(img_byte_arr, format='PNG')
                self.profile_image_data = img_byte_arr.getvalue()
                
                messagebox.showinfo("Success", "Profile picture uploaded. Click 'Save Changes' to save.")
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load image: {str(e)}")
    
    def verify_email(self):
        """Send verification email with OTP"""
        email = self.email_entry.get().strip()
        
        # Validate email format
        if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
            messagebox.showerror("Error", "Please enter a valid email address")
            return
        
        # Generate OTP
        self.otp = ''.join(random.choices(string.digits, k=6))
        
        # Save email for verification
        self.verified_email = email
        
        # Show OTP entry
        self.otp_frame.grid()
        
        # Send OTP via email
        try:
            # In a real application, you would send an actual email here
            # For demo purposes, we'll just show the OTP
            messagebox.showinfo("OTP Sent", f"For testing purposes, your OTP is: {self.otp}\n\nIn a real application, this would be sent to your email.")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to send verification email: {str(e)}")
    
    def verify_otp(self):
        """Verify entered OTP"""
        entered_otp = self.otp_entry.get().strip()
        
        if not self.otp:
            messagebox.showerror("Error", "Please request an OTP first")
            return
        
        if entered_otp == self.otp:
            messagebox.showinfo("Success", "Email verified successfully")
            # Disable further edits to email until saved
            self.email_entry.config(state="disabled")
            self.otp_frame.grid_remove()
        else:
            messagebox.showerror("Error", "Invalid OTP. Please try again")
    
    def change_password(self):
        """Change student password"""
        current_pwd = self.current_pwd_entry.get()
        new_pwd = self.new_pwd_entry.get()
        confirm_pwd = self.confirm_pwd_entry.get()
        
        if not current_pwd or not new_pwd or not confirm_pwd:
            messagebox.showerror("Error", "All password fields are required")
            return
        
        if new_pwd != confirm_pwd:
            messagebox.showerror("Error", "New passwords do not match")
            return
        
        if len(new_pwd) < 6:
            messagebox.showerror("Error", "Password must be at least 6 characters long")
            return
        
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            # Verify current password
            cursor.execute("SELECT password FROM student_auth WHERE student_id = %s", 
                         (self.student_id,))
            auth = cursor.fetchone()
            
            if not auth:
                messagebox.showerror("Error", "No authentication record found")
                return
            
            stored_hash = auth['password']
            if isinstance(stored_hash, bytes):
                stored_hash = stored_hash.decode('utf-8')
            
            # Check current password
            if not bcrypt.checkpw(current_pwd.encode('utf-8'), stored_hash.encode('utf-8')):
                messagebox.showerror("Error", "Current password is incorrect")
                return
            
            # Hash new password
            hashed_password = bcrypt.hashpw(new_pwd.encode('utf-8'), bcrypt.gensalt())
            
            # Update password
            cursor.execute("""
                UPDATE student_auth 
                SET password = %s
                WHERE student_id = %s
            """, (hashed_password, self.student_id))
            
            conn.commit()
            
            # Clear password fields
            self.current_pwd_entry.delete(0, tk.END)
            self.new_pwd_entry.delete(0, tk.END)
            self.confirm_pwd_entry.delete(0, tk.END)
            
            messagebox.showinfo("Success", "Password changed successfully")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to change password: {str(e)}")
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()
    
    def save_profile(self):
        """Save profile changes to database"""
        email = self.verified_email if self.verified_email else self.email_entry.get().strip()
        
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            # Check if profile exists
            cursor.execute("SELECT id FROM student_profiles WHERE student_id = %s", 
                         (self.student_id,))
            
            profile_exists = cursor.fetchone()
            
            if profile_exists:
                # Update existing profile
                cursor.execute("""
                    UPDATE student_profiles 
                    SET email = %s, profile_image = %s
                    WHERE student_id = %s
                """, (email, self.profile_image_data, self.student_id))
            else:
                # Create new profile
                cursor.execute("""
                    INSERT INTO student_profiles (student_id, email, profile_image)
                    VALUES (%s, %s, %s)
                """, (self.student_id, email, self.profile_image_data))
            
            conn.commit()
            
            messagebox.showinfo("Success", "Profile updated successfully")
            self.root.destroy()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save profile: {str(e)}")
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()