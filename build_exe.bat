@echo off
echo ==========================================
echo       CyberEQ Builder (Windows)
echo ==========================================

echo [1/3] Installing Python Dependencies...
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo Failed to install dependencies.
    pause
    exit /b %errorlevel%
)

echo [2/3] Building Executable with PyInstaller...
rem --onefile: Create a single .exe file
rem --windowed: Do not show console window
rem --paths src: Add src to python path during build
pyinstaller --noconfirm --onefile --windowed --name "CyberEQ" --paths src src/main.py

if %errorlevel% neq 0 (
    echo Build Failed!
    pause
    exit /b %errorlevel%
)

echo [3/3] Build Complete!
echo.
echo You can find your app in the "dist" folder: dist\CyberEQ.exe
echo.
echo IMPORTANT: Ensure ffmpeg.exe is installed on your system or placed
echo next to the generated .exe file for audio loading to work.
echo.
pause
