import os
import cv2
import mysql.connector
import pickle
import numpy as np
from datetime import datetime
from tkinter import *
from tkinter import ttk, messagebox
from PIL import Image, ImageTk

# Use facenet-pytorch for accurate face recognition
USE_FACENET = True

if USE_FACENET:
    import torch
    from facenet_pytorch import InceptionResnetV1
    from torchvision import transforms
    from sklearn.metrics.pairwise import cosine_similarity

    # Initialize FaceNet Model (pretrained on VGGFace2)
    model = InceptionResnetV1(pretrained='vggface2').eval()
    preprocess = transforms.Compose([
        transforms.Resize((160, 160)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.5, 0.5, 0.5], std=[0.5, 0.5, 0.5])
    ])
else:
    import face_recognition

try:
    from mtcnn import MTCNN  # Face detection using MTCNN
except ImportError:
    messagebox.showerror("Error", "MTCNN is not installed! Run: pip install mtcnn")
    exit()

class FaceRecognition:
    def __init__(self, master, user_role='admin', user_id=None):
        # Basic setup with error handling
        try:
            self.master = master
            self.root = master
            self.user_role = user_role.lower()
            self.user_id = user_id
            
            print(f"Initializing FaceRecognition with role={user_role}, id={user_id}")
            
                    # Database configuration - using centralized config
        from config import Config
        self.db_config = Config.DATABASE_CONFIG
            
            # Verify teacher exists if in teacher mode
            if self.user_role == 'teacher' and self.user_id is not None:
                if not self.verify_teacher_exists():
                    messagebox.showerror("Error", f"Teacher ID {user_id} not found in database!")
                    return
            
            # Configure window
            self.root.geometry("1530x790+0+0")
            self.root.title(f"Face Recognition System - {user_role.capitalize()} View")

            # Initialize UI components
            self.setup_background()
            self.setup_ui()

            # Attendance tracking variables
            self.attendance_marked = set()
            self.current_subject = None
            self.current_year = None
            self.current_division = None
            self.current_subdivision = None

            # Load Face Encodings
            self.known_face_encodings, self.known_face_ids = self.load_face_encodings()

            # Initialize MTCNN Detector
            self.detector = MTCNN()
            
            print("FaceRecognition initialization completed successfully")
            
        except Exception as e:
            print(f"Error during FaceRecognition initialization: {e}")
            messagebox.showerror("Initialization Error", f"Failed to initialize face recognition: {str(e)}")

    def verify_teacher_exists(self):
        """Check if the teacher_id exists in the database"""
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor()
            cursor.execute("SELECT 1 FROM teachers WHERE teacher_id = %s", (self.user_id,))
            result = cursor.fetchone() is not None
            cursor.close()
            conn.close()
            return result
        except Exception as e:
            print(f"Database error verifying teacher: {e}")
            messagebox.showerror("Database Error", f"Error verifying teacher: {str(e)}")
            return False

    def setup_background(self):
        """Set up the background image"""
        try:
            # Create a simple white background if image fails
            bg_frame = Frame(self.root, bg="white")
            bg_frame.place(x=0, y=0, width=1530, height=790)
            
            # Try to load image
            images_folder = os.path.join(os.path.dirname(__file__), "images")
            bg_image_path = os.path.join(images_folder, "bg2.jpg")
            
            if os.path.exists(bg_image_path):
                img = Image.open(bg_image_path).resize((1530, 790), Image.LANCZOS)
                self.photoimg_top = ImageTk.PhotoImage(img)
                f_lbl = Label(self.root, image=self.photoimg_top)
                f_lbl.place(x=0, y=0, width=1530, height=790)
        except Exception as e:
            print(f"Error loading background image: {e}")

    def debug_teacher_assignments(self, teacher_id):
        """Detailed diagnostic function for teacher subject assignments"""
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            print(f"\n===== DETAILED DEBUG: TEACHER {teacher_id} ASSIGNMENTS =====")
            
            # 1. Get basic teacher info
            cursor.execute("SELECT * FROM teachers WHERE teacher_id = %s", (teacher_id,))
            teacher = cursor.fetchone()
            if teacher:
                print(f"Teacher: {teacher['username']}, ID: {teacher['teacher_id']}")
                print(f"Direct subject_id: {teacher['subject_id']}")
                
                # 2. Show all subjects for reference
                cursor.execute("SELECT subject_id, subject_name FROM subjects ORDER BY subject_id")
                all_subjects = cursor.fetchall()
                print("\nAll subjects in database:")
                for subj in all_subjects:
                    print(f"  ID: {subj['subject_id']} - Name: {subj['subject_name']}")
                
                # 3. Direct assignment check
                direct_subject_id = teacher['subject_id']
                if direct_subject_id:
                    cursor.execute("SELECT subject_name FROM subjects WHERE subject_id = %s", (direct_subject_id,))
                    direct_result = cursor.fetchone()
                    if direct_result:
                        print(f"\nDirect assignment: {direct_result['subject_name']} (ID: {direct_subject_id})")
                    else:
                        print(f"\nDirect assignment ID {direct_subject_id} doesn't match any subject!")
                else:
                    print("\nNo direct subject assignment")
                
                # 4. Junction table check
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
                
                # 5. Check raw database entries for junction table
                cursor.execute("SELECT * FROM teacher_subjects WHERE teacher_id = %s", (teacher_id,))
                raw_junctions = cursor.fetchall()
                if raw_junctions:
                    print("\nRaw junction table entries:")
                    for entry in raw_junctions:
                        print(f"  - teacher_id: {entry['teacher_id']}, subject_id: {entry['subject_id']}")
            else:
                print(f"No teacher found with ID {teacher_id}")
            
            print("===== END DETAILED DEBUG =====\n")
            
        except Exception as e:
            print(f"Debug error: {e}")
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()

    def setup_ui(self):
        """Initialize all UI components"""
        # Control frame
        control_frame = Frame(self.root, bg="white")
        control_frame.place(x=50, y=50, width=1430, height=100)
        
        # Subject Dropdown
        subject_label = Label(control_frame, text="Subject:", font=("Arial", 12, "bold"), bg="white")
        subject_label.grid(row=0, column=0, padx=10, pady=10, sticky=W)
        
        self.var_subject = StringVar()
        self.var_subject.set("Select Subject")
        self.subject_dropdown = ttk.Combobox(
            control_frame,
            textvariable=self.var_subject,
            state="readonly",
            font=("Arial", 12),
            width=25
        )
        self.subject_dropdown.grid(row=0, column=1, padx=10, pady=10, sticky=W)
        self.load_subjects()

        # Year Dropdown
        year_label = Label(control_frame, text="Year:", font=("Arial", 12, "bold"), bg="white")
        year_label.grid(row=0, column=2, padx=10, pady=10, sticky=W)
        
        self.var_year = StringVar()
        self.var_year.set("All Years")
        self.year_dropdown = ttk.Combobox(
            control_frame,
            textvariable=self.var_year,
            state="readonly",
            font=("Arial", 12),
            width=15
        )
        self.year_dropdown.grid(row=0, column=3, padx=10, pady=10, sticky=W)
        self.year_dropdown['values'] = ['All Years', '1', '2', '3', '4']

        # Division Dropdown
        division_label = Label(control_frame, text="Division:", font=("Arial", 12, "bold"), bg="white")
        division_label.grid(row=0, column=4, padx=10, pady=10, sticky=W)
        
        self.var_division = StringVar()
        self.var_division.set("All Divisions")
        self.division_dropdown = ttk.Combobox(
            control_frame,
            textvariable=self.var_division,
            state="readonly",
            font=("Arial", 12),
            width=15
        )
        self.division_dropdown.grid(row=0, column=5, padx=10, pady=10, sticky=W)
        self.load_divisions()
        self.division_dropdown.bind("<<ComboboxSelected>>", self.update_subdivision_dropdown)

        # Subdivision Dropdown
        subdivision_label = Label(control_frame, text="Subdivision:", font=("Arial", 12, "bold"), bg="white")
        subdivision_label.grid(row=0, column=6, padx=10, pady=10, sticky=W)
        
        self.var_subdivision = StringVar()
        self.var_subdivision.set("All Subdivisions")
        self.subdivision_dropdown = ttk.Combobox(
            control_frame,
            textvariable=self.var_subdivision,
            state="readonly",
            font=("Arial", 12),
            width=15
        )
        self.subdivision_dropdown.grid(row=0, column=7, padx=10, pady=10, sticky=W)
        self.update_subdivision_dropdown()

        # Face Recognition Button
        b1_1 = Button(self.root, text="Start Face Recognition", command=self.face_recog, cursor="hand2",
                     font=("Arial", 14, "bold"), bg="#4CAF50", fg="white", bd=0)
        b1_1.place(x=550, y=420, width=400, height=50)

    def load_subjects(self):
        """Load subjects based on role - using ONLY junction table for all teachers"""
        try:
            # Run detailed debug
            if self.user_role == 'teacher' and self.user_id is not None:
                self.debug_teacher_assignments(self.user_id)
                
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
            
            self.subject_dropdown['values'] = ["Select Subject"] + subjects
            return subjects
            
        except Exception as e:
            print(f"Subject loading error: {e}")
            return []
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()

    def load_divisions(self):
        """Load divisions with teacher-specific assignments"""
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor()
            
            if self.user_role == 'admin':
                cursor.execute("SELECT DISTINCT division FROM divisions ORDER BY division")
                divisions = ['All Divisions'] + [row[0] for row in cursor.fetchall()]
            else:
                # Get teacher's specific division
                cursor.execute("""
                    SELECT d.division
                    FROM divisions d
                    JOIN teachers t ON d.id = t.division_id
                    WHERE t.teacher_id = %s
                """, (self.user_id,))
                
                division_result = cursor.fetchone()
                
                if division_result:
                    divisions = ['All Divisions', division_result[0]]
                else:
                    # No specific division assigned
                    divisions = ['All Divisions']
                    # Optional: Get all divisions for teachers without specific assignment
                    cursor.execute("SELECT DISTINCT division FROM divisions ORDER BY division")
                    all_divisions = [row[0] for row in cursor.fetchall()]
                    if all_divisions:
                        divisions.extend(all_divisions)
            
            self.division_dropdown['values'] = divisions
            return divisions
            
        except Exception as e:
            print(f"Division loading error: {e}")
            return ['All Divisions']
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()

    def update_subdivision_dropdown(self, event=None):
        """Update subdivisions based on selected division and role"""
        division = self.var_division.get()
        
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor()
            
            if division == "All Divisions":
                subdivisions = ['All Subdivisions']
            else:
                if self.user_role == 'admin':
                    cursor.execute("""
                        SELECT DISTINCT subdivision 
                        FROM divisions 
                        WHERE division = %s
                        ORDER BY subdivision
                    """, (division,))
                    subdivisions = ['All Subdivisions'] + [row[0] for row in cursor.fetchall()]
                else:
                    # For teachers, show only their assigned subdivision if it matches the selected division
                    cursor.execute("""
                        SELECT d.subdivision 
                        FROM divisions d
                        JOIN teachers t ON d.id = t.division_id
                        WHERE t.teacher_id = %s AND d.division = %s
                    """, (self.user_id, division))
                    
                    result = cursor.fetchone()
                    if result:
                        subdivisions = ['All Subdivisions', result[0]]
                    else:
                        # If no specific subdivision assigned, show all for the selected division
                        cursor.execute("""
                            SELECT DISTINCT subdivision 
                            FROM divisions 
                            WHERE division = %s
                            ORDER BY subdivision
                        """, (division,))
                        subdivisions = ['All Subdivisions'] + [row[0] for row in cursor.fetchall()]
            
            self.subdivision_dropdown['values'] = subdivisions
            self.subdivision_dropdown.current(0)
            
        except Exception as e:
            print(f"Subdivision loading error: {e}")
            return ['All Subdivisions']
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()

    def load_face_encodings(self):
        """Load face encodings from the pickle file"""
        try:
            encoding_file = os.path.join(os.path.dirname(__file__), "face_encodings.pkl")
            
            if not os.path.exists(encoding_file):
                messagebox.showinfo("Information", "No face encodings found. Please train the system first.")
                return [], []
                
            with open(encoding_file, 'rb') as f:
                data = pickle.load(f)
                return data["encodings"], data["ids"]
                
        except Exception as e:
            print(f"Encoding loading error: {e}")
            return [], []

    def face_recog(self):
        """Start face recognition process"""
        subject = self.var_subject.get()
        year = self.var_year.get()
        division = self.var_division.get()
        subdivision = self.var_subdivision.get()
        
        if subject == "Select Subject":
            messagebox.showwarning("Warning", "Please select a subject")
            return
            
        # Store current selections
        self.current_subject = subject
        self.current_year = None if year == "All Years" else year
        self.current_division = None if division == "All Divisions" else division
        self.current_subdivision = None if subdivision == "All Subdivisions" else subdivision
        
        # Reset attendance set for new session
        self.attendance_marked = set()
        
        # Create info label
        info_label = Label(self.root, text=f"Starting face recognition for {subject}...", 
                         font=("Arial", 14, "bold"), bg="white", fg="green")
        info_label.place(x=550, y=370, width=400, height=30)
        self.root.update()
        
        # Check if we have encodings
        if not self.known_face_encodings:
            messagebox.showwarning("Warning", "No face encodings available. Please train the system first.")
            info_label.destroy()
            return
        
        # Open camera
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            messagebox.showerror("Error", "Failed to open camera. Please check your camera connection.")
            info_label.destroy()
            return
            
        try:
            while True:
                success, img = cap.read()
                if not success:
                    messagebox.showerror("Error", "Failed to read frame from camera.")
                    break
                # Mirror the image (flip horizontally) for more natural user experience
                img = cv2.flip(img, 1)
                    
                # Resize for faster processing
                img_small = cv2.resize(img, (0, 0), None, 0.25, 0.25)
                img_small = cv2.cvtColor(img_small, cv2.COLOR_BGR2RGB)
                
                # Detect faces using MTCNN
                faces = self.detector.detect_faces(img_small)
                
                for face in faces:
                    x, y, w, h = face['box']
                    # Scale back to original size
                    x, y, w, h = x * 4, y * 4, w * 4, h * 4
                    
                    # Extract face
                    face_img = img[y:y+h, x:x+w]
                    if face_img.size == 0:
                        continue
                        
                    # Recognize and mark attendance
                    student_id = self.recognize_face(face_img)
                    if student_id and student_id not in self.attendance_marked:
                        if self.mark_attendance(student_id):
                            self.attendance_marked.add(student_id)
                            print(f"Marked attendance for student {student_id}")
                    
                    # Draw rectangle around face
                    cv2.rectangle(img, (x, y), (x+w, y+h), (0, 255, 0), 2)
                
                # Display camera feed
                cv2.imshow('Attendance System', img)
                
                # Check for exit key
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
                    
                # Update UI
                self.root.update_idletasks()
                self.root.update()
                
        except Exception as e:
            messagebox.showerror("Error", f"Face recognition error: {str(e)}")
            print(f"Face recognition error: {str(e)}")
        finally:
            cap.release()
            cv2.destroyAllWindows()
            info_label.destroy()

    def recognize_face(self, face_img):
        """Recognize face using facenet or face_recognition"""
        try:
            if USE_FACENET:
                # Convert to PIL Image
                pil_img = Image.fromarray(cv2.cvtColor(face_img, cv2.COLOR_BGR2RGB))
                
                # Preprocess the image
                face_tensor = preprocess(pil_img).unsqueeze(0)
                
                # Get embedding
                with torch.no_grad():
                    embedding = model(face_tensor).numpy()[0]
                
                # Compare with known embeddings
                best_match = -1
                best_similarity = -1
                threshold = 0.6  # Similarity threshold
                
                for i, known_encoding in enumerate(self.known_face_encodings):
                    # Calculate cosine similarity
                    similarity = cosine_similarity([embedding], [known_encoding])[0][0]
                    
                    if similarity > threshold and similarity > best_similarity:
                        best_similarity = similarity
                        best_match = i
                
                if best_match != -1:
                    return self.known_face_ids[best_match]
                else:
                    return None
            else:
                # Use face_recognition library
                rgb_img = cv2.cvtColor(face_img, cv2.COLOR_BGR2RGB)
                encodings = face_recognition.face_encodings(rgb_img, model="small")
                
                if not encodings:
                    return None
                    
                encoding = encodings[0]
                
                # Compare with known encodings
                match_results = face_recognition.compare_faces(self.known_face_encodings, encoding, tolerance=0.5)
                face_distances = face_recognition.face_distance(self.known_face_encodings, encoding)
                
                if True in match_results:
                    best_match_index = match_results.index(True)
                    return self.known_face_ids[best_match_index]
                else:
                    return None
                    
        except Exception as e:
            print(f"Recognition error: {str(e)}")
            return None

    def mark_attendance(self, student_id):
        """Mark attendance for recognized student"""
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor(dictionary=True)
            
            # Build query filters based on current selections
            filters = ["s.id = %s"]
            params = [student_id]
            
            # Add selected criteria
            if self.current_year:
                filters.append("s.year = %s")
                params.append(self.current_year)
                
            if self.current_division:
                filters.append("s.division = %s")
                params.append(self.current_division)
                
            if self.current_subdivision:
                filters.append("s.subdivision = %s")
                params.append(self.current_subdivision)
                
            # Build query
            query = f"""
                SELECT s.id, s.name, s.roll_no, s.year, s.division, s.subdivision
                FROM student s
                WHERE {' AND '.join(filters)}
            """
            
            cursor.execute(query, params)
            student = cursor.fetchone()
            
            if not student:
                print(f"Student ID {student_id} doesn't match current filters: Year={self.current_year}, Division={self.current_division}, Subdivision={self.current_subdivision}")
                return False
                
            # Get subject ID
            cursor.execute("SELECT subject_id FROM subjects WHERE subject_name = %s", (self.current_subject,))
            subject_result = cursor.fetchone()
            
            if not subject_result:
                messagebox.showerror("Error", f"Subject '{self.current_subject}' not found in database")
                return False
                
            subject_id = subject_result['subject_id']
            
            # Check if attendance already recorded today
            now = datetime.now()
            date = now.strftime('%Y-%m-%d')
            time = now.strftime('%H:%M:%S')
            
            cursor.execute("""
                SELECT 1 FROM attendance 
                WHERE student_id = %s AND subject_id = %s AND attendance_date = %s
            """, (student_id, subject_id, date))
            
            if cursor.fetchone():
                print(f"Attendance already marked for student {student_id} today")
                return False
                
            # Insert attendance record
            cursor.execute("""
                INSERT INTO attendance (student_id, subject_id, attendance_date, attendance_time, status)
                VALUES (%s, %s, %s, %s, %s)
            """, (student_id, subject_id, date, time, "Present"))
            
            conn.commit()
            
            # Display notification
            student_info = f"{student['name']} (Roll: {student['roll_no']})"
            print(f"Attendance marked: {student_info}, Subject: {self.current_subject}, Time: {time}")
            
            # Create temporary notification
            notification_label = Label(self.root, 
                                      text=f"✓ {student_info} - Present", 
                                      font=("Arial", 12, "bold"), 
                                      bg="#4CAF50", 
                                      fg="white")
            notification_label.place(x=550, y=480, width=400, height=40)
            
            # Remove notification after 3 seconds
            self.root.after(3000, lambda: notification_label.destroy())
            
            return True
            
        except Exception as e:
            messagebox.showerror("Error", f"Database error marking attendance: {str(e)}")
            print(f"Attendance marking error: {str(e)}")
            return False
        finally:
            if 'conn' in locals() and conn.is_connected():
                cursor.close()
                conn.close()