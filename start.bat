@echo off
REM Startup script for Smart Agriculture System (Windows)

echo 🌱 Starting Smart Agriculture Monitoring System...

REM Check if Python virtual environment exists
if not exist "venv" (
    echo Creating Python virtual environment...
    python -m venv venv
)

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Install Python dependencies
echo Installing Python dependencies...
python -m pip install --upgrade pip
pip install -r requirements.txt

REM Initialize database
echo Initializing database...
python -c "from app.database import init_db; init_db(); print('Database initialized')"

REM Start backend in background
echo Starting backend server...
start "Smart Agriculture Backend" cmd /k "venv\Scripts\activate.bat && uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"

REM Wait for backend to start
timeout /t 3 /nobreak >nul

REM Install frontend dependencies
echo Installing frontend dependencies...
cd frontend
if not exist "node_modules" (
    npm install
)

REM Start frontend dev server
echo Starting frontend dev server...
start "Smart Agriculture Frontend" cmd /k "npm run dev"

cd ..

echo.
echo ✅ System started!
echo.
echo 📊 Dashboard: http://localhost:5173
echo 🔧 API Docs:  http://localhost:8000/docs
echo 🌐 API Base:  http://localhost:8000
echo.
echo Press Ctrl+C in the backend/frontend windows to stop.

pause