#!/bin/bash
# Development startup script for homelab tracker

cd /home/jjesse/homelab-2

# Activate virtual environment
source venv/bin/activate

echo "🐍 Virtual environment activated"
echo "📍 Current directory: $(pwd)"
echo "🔧 Python: $(which python3)"
echo "📦 Pip: $(which pip)"
echo ""

# Check if .env exists
if [ ! -f .env ]; then
    echo "📝 Creating .env file from template..."
    cp .env.example .env
fi

echo "🚀 Ready to run Flask app!"
echo "To start the app: python3 app.py"
echo "To install packages: pip install package_name"
echo "To deactivate: deactivate"
echo ""

# Start a bash shell with the virtual environment active
bash