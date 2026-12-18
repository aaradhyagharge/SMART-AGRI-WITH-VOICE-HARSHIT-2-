#!/bin/bash
# Startup script for Smart Agriculture System

set -e

echo "🌱 Starting Smart Agriculture Monitoring System..."

# Check if Python virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating Python virtual environment..."
    python -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install Python dependencies
echo "Installing Python dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Initialize database
echo "Initializing database..."
python -c "from app.database import init_db; init_db(); print('Database initialized')"

# Start backend
echo "Starting backend server..."
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!

# Wait for backend to start
sleep 3

# Install frontend dependencies
echo "Installing frontend dependencies..."
cd frontend
if [ ! -d "node_modules" ]; then
    npm install
fi

# Build frontend for production or start dev server
if [ "$1" = "prod" ]; then
    echo "Building frontend for production..."
    npm run build
    # Serve static files from backend
else
    echo "Starting frontend dev server..."
    npm run dev &
    FRONTEND_PID=$!
fi

# Function to cleanup on exit
cleanup() {
    echo "Shutting down..."
    kill $BACKEND_PID 2>/dev/null || true
    kill $FRONTEND_PID 2>/dev/null || true
    exit 0
}

trap cleanup SIGINT SIGTERM

# Wait for processes
wait $BACKEND_PID
wait $FRONTEND_PID 2>/dev/null || true