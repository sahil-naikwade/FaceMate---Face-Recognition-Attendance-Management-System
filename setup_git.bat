@echo off
echo ========================================
echo           FaceMate Git Setup
echo ========================================
echo.

echo Checking if Git is installed...
git --version >nul 2>&1
if %errorlevel% neq 0 (
    echo Git is not installed. Please install Git first:
    echo 1. Download Git from: https://git-scm.com/download/win
    echo 2. Install Git with default settings
    echo 3. Restart this script after installation
    pause
    exit /b 1
)

echo Git is installed. Initializing repository...
git init

echo Adding files to repository...
git add .

echo Creating initial commit...
git commit -m "Initial commit: FaceMate Face Recognition Attendance System"

echo.
echo ========================================
echo Repository setup completed!
echo ========================================
echo.
echo To push to GitHub/GitLab:
echo 1. Create a new repository on GitHub/GitLab
echo 2. Follow the instructions provided by the platform
echo 3. Run: git remote add origin <repository-url>
echo 4. Run: git push -u origin main
echo.
pause 