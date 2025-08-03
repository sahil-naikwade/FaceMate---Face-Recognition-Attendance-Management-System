import os
import cv2
import mysql.connector
import pickle
import threading
from tkinter import *
from tkinter import messagebox, simpledialog
from PIL import Image, ImageTk
import numpy as np
from mtcnn import MTCNN

# Use facenet-pytorch for face encoding (set to True to use alternative encoding)
USE_FACENET = True
if USE_FACENET:
    import torch
    from facenet_pytorch import InceptionResnetV1
    from torchvision import transforms
    # Initialize the facenet model (InceptionResnetV1 pretrained on VGGFace2)
    model = InceptionResnetV1(pretrained='vggface2').eval()
    preprocess = transforms.Compose([
        transforms.Resize((160, 160)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.5, 0.5, 0.5], std=[0.5, 0.5, 0.5])
    ])
else:
    import face_recognition

class Train:
    def __init__(self, root):
        self.root = root
        self.root.geometry("1530x790+0+0")
        self.root.title("Face Recognition System")

        title_lbl = Label(
            self.root,
            text="TRAIN DATA SET",
            font=("times new roman", 35, "bold"),
            bg="white",
            fg="darkblue"
        )
        title_lbl.place(x=0, y=0, width=1530, height=45)

        images_folder = os.path.join(os.path.dirname(__file__), "images")
        image_path = os.path.join(images_folder, "bg2.jpg")
        if not os.path.exists(image_path):
            messagebox.showerror("Error", "Background image (bg2.jpg) not found!")
            return

        img_top = Image.open(image_path).resize((1500, 800), Image.LANCZOS)
        self.photoimg_top = ImageTk.PhotoImage(img_top)
        f_lbl = Label(self.root, image=self.photoimg_top)
        f_lbl.place(x=0, y=0, width=1530, height=800)

        # Button for Capturing Images & Train
        b1_1 = Button(
            self.root,
            text="CAPTURE IMAGES & TRAIN",
            command=self.start_training_thread,
            cursor="hand2",
            font=("times new roman", 30, "bold"),
            bg="green",
            fg="white"
        )
        b1_1.place(x=500, y=380, width=700, height=60)

        # Button for Deleting Encodings (placed in top right corner)
        delete_btn = Button(
            self.root,
            text="DELETE ENCODINGS",
            command=self.delete_selected_encoding,
            cursor="hand2",
            font=("times new roman", 15, "bold"),
            bg="red",
            fg="white",
            activebackground="darkred"
        )
        delete_btn.place(x=13, y=5, width=300, height=35)

        # Initialize MTCNN for face detection
        self.detector = MTCNN()

    def delete_selected_encoding(self):
        """Allows user to select and delete specific encodings."""
        encoding_file = os.path.join(os.path.dirname(__file__), "face_encodings.pkl")
        
        if not os.path.exists(encoding_file):
            messagebox.showerror("Error", "No encodings file found!")
            return

        try:
            with open(encoding_file, "rb") as f:
                data = pickle.load(f)
            
            # Create dictionary of {id: encoding}
            all_face_encodings = dict(zip(data["ids"], data["encodings"]))
            
            if not all_face_encodings:
                messagebox.showinfo("Info", "No encodings found to delete!")
                return

            # Connect to database to get student names
            try:
                conn = mysql.connector.connect(
                    host="localhost", 
                    username="root", 
                    password="Sahil@2004", 
                    database="face_recognizer"
                )
                cursor = conn.cursor()
                cursor.execute("SELECT id, name, roll_no FROM student")
                students = cursor.fetchall()
                conn.close()
                
                # Create mapping of student_id to name and roll_no
                student_info = {str(s[0]): f"{s[1]} (Roll: {s[2]})" for s in students}
            except Exception as e:
                messagebox.showerror("Error", f"Database error: {str(e)}")
                student_info = {}

            # Prepare list of encodings with student info
            encoding_list = []
            for student_id in all_face_encodings.keys():
                display_text = student_info.get(str(student_id), f"ID: {student_id} (Name not found in DB)")
                encoding_list.append((student_id, display_text))

            # Create a simple dialog for selection
            self.delete_window = Toplevel(self.root)
            self.delete_window.title("Delete Encodings")
            self.delete_window.geometry("500x400")
            self.delete_window.resizable(False, False)
            
            Label(self.delete_window, text="Select encodings to delete:", font=("Arial", 12, "bold")).pack(pady=10)
            
            # Create scrollable list
            frame = Frame(self.delete_window)
            frame.pack(fill=BOTH, expand=True)
            
            scrollbar = Scrollbar(frame)
            scrollbar.pack(side=RIGHT, fill=Y)
            
            self.encoding_listbox = Listbox(
                frame, 
                selectmode=MULTIPLE, 
                yscrollcommand=scrollbar.set,
                font=("Arial", 11),
                width=60,
                height=15
            )
            self.encoding_listbox.pack(fill=BOTH, expand=True)
            scrollbar.config(command=self.encoding_listbox.yview)
            
            # Populate listbox with student info
            for idx, (student_id, display_text) in enumerate(encoding_list):
                self.encoding_listbox.insert(END, f"{student_id} - {display_text}")
                self.encoding_listbox.itemconfig(idx, {'bg': '#f0f0f0' if idx % 2 == 0 else 'white'})
            
            # Delete button
            delete_btn = Button(
                self.delete_window,
                text="DELETE SELECTED",
                command=lambda: self.confirm_deletion(all_face_encodings, encoding_file),
                font=("Arial", 12, "bold"),
                bg="red",
                fg="white"
            )
            delete_btn.pack(pady=10)
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load encodings: {str(e)}")

    def confirm_deletion(self, all_face_encodings, encoding_file):
        """Confirm and perform the deletion of selected encodings."""
        selected_indices = self.encoding_listbox.curselection()
        if not selected_indices:
            messagebox.showwarning("Warning", "No encodings selected!")
            return
            
        # Get the selected student IDs (first part before '-')
        selected_ids = []
        for idx in selected_indices:
            item_text = self.encoding_listbox.get(idx)
            student_id = int(item_text.split('-')[0].strip())
            selected_ids.append(student_id)
        
        # Confirm with user
        confirm = messagebox.askyesno(
            "Confirm Deletion",
            f"Are you sure you want to delete {len(selected_ids)} encoding(s)?\n"
            "This action cannot be undone."
        )
        if not confirm:
            return
        
        # Remove selected encodings
        for student_id in selected_ids:
            if student_id in all_face_encodings:
                del all_face_encodings[student_id]
        
        # Save updated encodings
        try:
            data_to_save = {
                "encodings": list(all_face_encodings.values()),
                "ids": list(all_face_encodings.keys())
            }
            with open(encoding_file, "wb") as f:
                pickle.dump(data_to_save, f)
            
            messagebox.showinfo("Success", f"Deleted {len(selected_ids)} encoding(s) successfully!")
            self.delete_window.destroy()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save updated encodings: {str(e)}")

    def start_training_thread(self):
        """Starts training in a separate thread to prevent freezing."""
        threading.Thread(target=self.capture_and_train, daemon=True).start()

    def capture_and_train(self):
        data_dir = os.path.join(os.path.dirname(__file__), "data")
        os.makedirs(data_dir, exist_ok=True)

        # Load existing encodings (if any) so that we can resume from the next student.
        encoding_file = os.path.join(os.path.dirname(__file__), "face_encodings.pkl")
        if os.path.exists(encoding_file):
            try:
                with open(encoding_file, "rb") as f:
                    data = pickle.load(f)
                loaded_ids = data.get("ids", [])
                loaded_encodings = data.get("encodings", [])
                # Convert stored IDs to native Python integers
                all_face_encodings = {int(id_): enc for id_, enc in zip(loaded_ids, loaded_encodings)}
                print(f"Loaded encodings for {len(all_face_encodings)} students from existing file.")
            except Exception as e:
                print(f"Error loading existing encodings: {e}")
                all_face_encodings = {}
        else:
            all_face_encodings = {}

        # Connect to MySQL database and fetch student records.
        try:
            conn = mysql.connector.connect(
                host="localhost", username="root", password="Sahil@2004", database="face_recognizer"
            )
            cursor = conn.cursor()
            cursor.execute("SELECT id, name, roll_no FROM student")
            students = cursor.fetchall()
            conn.close()
        except Exception as e:
            messagebox.showerror("Error", f"Database connection failed: {str(e)}")
            return

        if not students:
            messagebox.showerror("Error", "No student data found in the database!")
            return

        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            messagebox.showerror("Error", "❌ Camera not found! Please check your webcam.")
            return
        
        cap.set(3, 640)  # Set width
        cap.set(4, 480)  # Set height

        stop_training = False
        # Loop over each student in the database.
        for student in students:
            if stop_training:
                break
            student_id, name, roll_no = student
            # If the student's encoding is already recorded, skip to the next student.
            if int(student_id) in all_face_encodings:
                print(f"Skipping {name} ({roll_no}) as encoding already exists.")
                continue

            img_count = 0
            print(f"Capturing images for: {name} ({roll_no})")
            student_faces = []

            while True:
                ret, frame = cap.read()
                if not ret:
                    print("❌ Camera error! Retrying...")
                    continue
                # Mirror the frame horizontally (flip on vertical axis)
                frame = cv2.flip(frame, 1)

                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                detections = self.detector.detect_faces(rgb_frame)

                # Draw detection rectangles for visual feedback.
                for detection in detections:
                    x, y, w, h = detection["box"]
                    top, right, bottom, left = y, x + w, y + h, x
                    cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 3)
                    cv2.putText(frame, f"{name} ({roll_no})", (left, top - 10),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

                cv2.imshow("Capturing Images", frame)
                key = cv2.waitKey(1) & 0xFF

                # Press SPACEBAR to capture images for this student.
                if key == ord(' '):
                    while img_count < 50:
                        ret, frame = cap.read()
                        if not ret:
                            continue
                        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                        detections = self.detector.detect_faces(rgb_frame)
                        for detection in detections:
                            x, y, w, h = detection["box"]
                            top, right, bottom, left = y, x + w, y + h, x
                            face_image = rgb_frame[top:bottom, left:right]
                            if face_image.size == 0:
                                continue

                            if USE_FACENET:
                                from PIL import Image
                                face_pil = Image.fromarray(face_image)
                                face_tensor = preprocess(face_pil)
                                face_tensor = face_tensor.unsqueeze(0)  # Add batch dimension
                                with torch.no_grad():
                                    encoding = model(face_tensor)
                                encoding = encoding.cpu().numpy()[0]
                            else:
                                import face_recognition
                                encoding_list = face_recognition.face_encodings(
                                    rgb_frame, [(top, right, bottom, left)]
                                )
                                if len(encoding_list) == 0:
                                    continue
                                encoding = encoding_list[0]

                            student_faces.append(encoding)
                            img_path = os.path.join(data_dir, f"{student_id}_{roll_no}_{name}_{img_count}.jpg")
                            cv2.imwrite(img_path, frame[top:bottom, left:right])
                            img_count += 1
                            print(f"Image {img_count} captured for {name}")

                        cv2.imshow("Capturing Images", frame)
                        if img_count >= 50:
                            print(f"✅ 50 Images Captured for {name}. Moving to next person.")
                            break
                    if student_faces:
                        mean_encoding = np.mean(student_faces, axis=0)
                        all_face_encodings[int(student_id)] = mean_encoding
                        print(f"✅ Encoding saved for {name} ({student_id})")
                    break  # Move to the next student.

                # Press 'A' to skip to the next student
                if key == ord('a'):
                    print(f"Skipping {name} ({roll_no}) on user request.")
                    break

                # Press 'Q' to stop training entirely
                if key == ord('q'):
                    print("Training Stopped by user.")
                    stop_training = True
                    break

        cap.release()
        cv2.destroyAllWindows()

        # Save all collected encodings to the pickle file.
        try:
            data_to_save = {
                "encodings": list(all_face_encodings.values()),
                "ids": list(all_face_encodings.keys())
            }
            with open(encoding_file, "wb") as f:
                pickle.dump(data_to_save, f)
            print(f"✅ Encodings successfully saved to {encoding_file}")
        except Exception as e:
            print(f"❌ Error saving encodings: {e}")

        if all_face_encodings:
            messagebox.showinfo("Result", "✅ Image capturing & Training completed successfully!")
        else:
            messagebox.showerror("Result", "❌ No encodings were captured. Please try training again.")

if __name__ == "__main__":
    root = Tk()
    obj = Train(root)
    root.mainloop()