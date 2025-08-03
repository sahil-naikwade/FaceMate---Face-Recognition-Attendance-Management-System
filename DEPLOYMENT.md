# FaceMate Deployment Guide

This guide provides step-by-step instructions for deploying the FaceMate application in different environments.

## Prerequisites

- Python 3.8 or higher
- MySQL 8.0 or higher
- Git
- Webcam (for face recognition features)

## Quick Start

### 1. Clone and Setup

```bash
# Clone the repository
git clone <repository-url>
cd attend-me-master

# Run the setup script
python setup.py
```

### 2. Configure Environment

```bash
# Copy environment template
cp env.example .env

# Edit the .env file with your settings
nano .env  # or use your preferred editor
```

### 3. Database Setup

```bash
# Create database
mysql -u root -p -e "CREATE DATABASE face_recognizer;"

# Import schema
mysql -u root -p face_recognizer < database_schema.sql
```

### 4. Run Application

```bash
# Activate virtual environment
source venv/bin/activate  # Linux/macOS
# or
venv\Scripts\activate     # Windows

# Start the application
python main.py
```

## Detailed Installation

### Step 1: System Requirements

#### Windows
- Python 3.8+ from python.org
- MySQL Server 8.0+ from mysql.com
- Git from git-scm.com

#### Linux (Ubuntu/Debian)
```bash
sudo apt update
sudo apt install python3 python3-pip python3-venv mysql-server git
```

#### macOS
```bash
# Install Homebrew if not installed
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Install dependencies
brew install python3 mysql git
```

### Step 2: Python Environment

```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate  # Linux/macOS
# or
venv\Scripts\activate     # Windows

# Upgrade pip
pip install --upgrade pip

# Install requirements
pip install -r requirements.txt
```

### Step 3: MySQL Configuration

#### Install MySQL
- **Windows**: Download from mysql.com
- **Linux**: `sudo apt install mysql-server`
- **macOS**: `brew install mysql`

#### Secure MySQL Installation
```bash
# Start MySQL service
sudo systemctl start mysql  # Linux
# or
brew services start mysql   # macOS

# Secure installation
sudo mysql_secure_installation
```

#### Create Database and User
```sql
-- Connect to MySQL as root
mysql -u root -p

-- Create database
CREATE DATABASE face_recognizer;

-- Create application user (optional but recommended)
CREATE USER 'facemate_user'@'localhost' IDENTIFIED BY 'your_secure_password';
GRANT ALL PRIVILEGES ON face_recognizer.* TO 'facemate_user'@'localhost';
FLUSH PRIVILEGES;
EXIT;
```

### Step 4: Application Configuration

#### Environment Variables
Create `.env` file with the following content:

```env
# Database Configuration
DB_HOST=localhost
DB_USER=root  # or facemate_user if you created a separate user
DB_PASSWORD=your_mysql_password
DB_NAME=face_recognizer

# Application Configuration
APP_ENV=production
DEBUG=False

# Security Configuration
SECRET_KEY=your_very_secure_secret_key_here
ENCRYPTION_KEY=your_very_secure_encryption_key_here

# Logging Configuration
LOG_LEVEL=INFO
LOG_FILE=facemate.log

# Face Recognition Configuration
USE_FACENET=True
FACE_ENCODINGS_THRESHOLD=0.6
```

#### Generate Secure Keys
```python
import secrets
import string

# Generate secret key
secret_key = ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(32))
print(f"SECRET_KEY={secret_key}")

# Generate encryption key
encryption_key = ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(32))
print(f"ENCRYPTION_KEY={encryption_key}")
```

### Step 5: Database Schema

```bash
# Import the complete database schema
mysql -u root -p face_recognizer < database_schema.sql
```

### Step 6: Directory Structure

The application will automatically create these directories:
```
attend-me-master/
├── data/                    # Student photos
├── AttendanceFiles/         # Attendance reports
├── attendance_records/      # Attendance data
├── student_portal_files/    # Student portal files
├── images/                  # Application images
└── logs/                   # Application logs
```

## Production Deployment

### Security Considerations

1. **Database Security**
   - Use strong passwords
   - Create dedicated database user
   - Restrict database access to application server only
   - Enable SSL connections

2. **Application Security**
   - Use HTTPS in production
   - Set secure environment variables
   - Regular security updates
   - Implement proper logging

3. **System Security**
   - Keep system updated
   - Use firewall rules
   - Regular backups
   - Monitor system resources

### Performance Optimization

1. **Database Optimization**
   - Regular database maintenance
   - Optimize queries
   - Use appropriate indexes
   - Monitor query performance

2. **Application Optimization**
   - Use connection pooling
   - Implement caching
   - Optimize image processing
   - Monitor memory usage

### Backup Strategy

#### Database Backup
```bash
# Create backup script
#!/bin/bash
DATE=$(date +%Y%m%d_%H%M%S)
mysqldump -u root -p face_recognizer > backup_$DATE.sql

# Restore from backup
mysql -u root -p face_recognizer < backup_20240101_120000.sql
```

#### Application Backup
```bash
# Backup important directories
tar -czf facemate_backup_$(date +%Y%m%d).tar.gz \
    data/ AttendanceFiles/ attendance_records/ \
    student_portal_files/ logs/ .env
```

## Troubleshooting

### Common Issues

1. **Database Connection Error**
   ```bash
   # Check MySQL service
   sudo systemctl status mysql
   
   # Check connection
   mysql -u root -p -e "SELECT 1;"
   ```

2. **Python Import Errors**
   ```bash
   # Reinstall requirements
   pip install -r requirements.txt --force-reinstall
   
   # Check Python version
   python --version
   ```

3. **Permission Errors**
   ```bash
   # Fix directory permissions
   chmod -R 755 data/ AttendanceFiles/ attendance_records/
   ```

4. **Camera Issues**
   ```bash
   # Check camera permissions
   ls -la /dev/video*
   
   # Test camera with OpenCV
   python -c "import cv2; cap = cv2.VideoCapture(0); print(cap.isOpened())"
   ```

### Log Analysis

Check application logs for detailed error information:
```bash
# View recent logs
tail -f facemate.log

# Search for errors
grep -i error facemate.log
```

## Monitoring

### System Monitoring
```bash
# Monitor system resources
htop
df -h
free -h

# Monitor MySQL
mysql -u root -p -e "SHOW PROCESSLIST;"
```

### Application Monitoring
- Check log files regularly
- Monitor database performance
- Track application usage
- Monitor disk space

## Updates and Maintenance

### Application Updates
```bash
# Pull latest changes
git pull origin main

# Update dependencies
pip install -r requirements.txt --upgrade

# Restart application
# (Stop and restart the application)
```

### Database Maintenance
```sql
-- Optimize tables
OPTIMIZE TABLE student, attendance, teachers;

-- Check table sizes
SELECT 
    table_name,
    ROUND(((data_length + index_length) / 1024 / 1024), 2) AS 'Size (MB)'
FROM information_schema.tables 
WHERE table_schema = 'face_recognizer';
```

## Support

For additional support:
- Check the troubleshooting section
- Review application logs
- Create an issue in the repository
- Contact the development team

## License

This project is licensed under the MIT License. See LICENSE file for details. 