# FaceMate - Face Recognition Attendance System

A comprehensive face recognition-based attendance management system built with Python, Tkinter, and MySQL.

## Features

- **Face Recognition**: Advanced face detection and recognition using MTCNN and FaceNet
- **Role-Based Access**: Separate interfaces for administrators and teachers
- **Student Management**: Complete student registration and management system
- **Attendance Tracking**: Real-time attendance marking with face recognition
- **Reports**: Comprehensive attendance reports and analytics
- **Student Portal**: Web-based portal for students to view their attendance
- **Teacher Management**: Admin interface for managing teacher accounts
- **Help Desk**: Support system for teachers

## Technology Stack

- **Backend**: Python 3.8+
- **GUI**: Tkinter with Sun Valley theme
- **Database**: MySQL 8.0+
- **Face Recognition**: MTCNN + FaceNet (PyTorch)
- **Image Processing**: OpenCV, PIL
- **Machine Learning**: scikit-learn, torch

## Prerequisites

- Python 3.8 or higher
- MySQL Server 8.0 or higher
- Webcam for face recognition
- Git

## Installation

### 1. Clone the Repository

```bash
git clone <repository-url>
cd attend-me-master
```

### 2. Create Virtual Environment

```bash
python -m venv venv

# On Windows
venv\Scripts\activate

# On macOS/Linux
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Set Up Environment Variables

Copy the example environment file and configure your settings:

```bash
cp env.example .env
```

Edit the `.env` file with your database credentials:

```env
# Database Configuration
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_NAME=face_recognizer

# Application Configuration
APP_ENV=development
DEBUG=True

# Security Configuration
SECRET_KEY=your_secret_key_here
ENCRYPTION_KEY=your_encryption_key_here

# Logging Configuration
LOG_LEVEL=INFO
LOG_FILE=facemate.log

# Face Recognition Configuration
USE_FACENET=True
FACE_ENCODINGS_THRESHOLD=0.6
```

### 5. Set Up Database

1. Create a MySQL database:
```sql
CREATE DATABASE face_recognizer;
```

2. Import the database schema:
```bash
mysql -u root -p face_recognizer < face_recognizer.sql
```

### 6. Create Required Directories

The application will automatically create the following directories:
- `data/` - Student photos
- `AttendanceFiles/` - Attendance reports
- `attendance_records/` - Attendance data
- `student_portal_files/` - Student portal files
- `images/` - Application images

## Usage

### Starting the Application

```bash
python main.py
```

### Default Login Credentials

- **Admin**: Username: `admin`, Password: `admin123`
- **Teacher**: Use the teacher registration system or contact admin

### Key Features

#### For Administrators:
- Student management (add, edit, delete)
- Teacher account management
- System configuration
- Full attendance reports
- Database management

#### For Teachers:
- Face recognition attendance marking
- Subject-specific attendance tracking
- Student attendance reports
- Help desk access

#### For Students:
- View personal attendance records
- Access attendance history
- Download attendance reports

## Project Structure

```
attend-me-master/
├── main.py                     # Main application entry point
├── config.py                   # Configuration management
├── db_manager.py              # Database operations
├── face_recognition_module.py  # Face recognition core
├── login.py                   # Authentication system
├── student.py                 # Student management
├── attendance.py              # Attendance management
├── train.py                   # Face training module
├── student_portal.py          # Student web portal
├── TeachersAccountManager.py  # Teacher management
├── AttendanceRecords.py       # Attendance reports
├── requirements.txt           # Python dependencies
├── env.example               # Environment variables template
├── .gitignore                # Git ignore rules
├── README.md                 # This file
└── images/                   # Application images
```

## Configuration

### Database Configuration

The application uses environment variables for database configuration. Make sure to set:

- `DB_HOST`: MySQL server host
- `DB_USER`: MySQL username
- `DB_PASSWORD`: MySQL password
- `DB_NAME`: Database name

### Face Recognition Settings

- `USE_FACENET`: Enable/disable FaceNet (default: True)
- `FACE_ENCODINGS_THRESHOLD`: Recognition threshold (default: 0.6)

## Security Features

- Environment variable-based configuration
- Role-based access control
- Secure password hashing
- Input validation and sanitization
- SQL injection prevention

## Troubleshooting

### Common Issues

1. **Database Connection Error**
   - Verify MySQL server is running
   - Check database credentials in `.env` file
   - Ensure database exists

2. **Face Recognition Not Working**
   - Check webcam permissions
   - Verify camera is not in use by another application
   - Ensure proper lighting conditions

3. **Import Errors**
   - Activate virtual environment
   - Install all requirements: `pip install -r requirements.txt`
   - Check Python version (3.8+ required)

4. **Permission Errors**
   - Ensure write permissions for data directories
   - Check file system permissions

### Logs

Application logs are stored in `facemate.log`. Check this file for detailed error information.

## Development

### Adding New Features

1. Follow the existing code structure
2. Use the centralized configuration system
3. Implement proper error handling
4. Add appropriate logging
5. Update documentation

### Code Style

- Follow PEP 8 guidelines
- Use type hints where appropriate
- Add docstrings to functions and classes
- Implement proper error handling

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For support and questions:
- Check the troubleshooting section
- Review the logs in `facemate.log`
- Create an issue in the repository

## Changelog

### Version 1.0.0
- Initial release
- Face recognition attendance system
- Role-based access control
- Student and teacher management
- Comprehensive reporting system

