#!/bin/bash

# Zscaler-friendly setup for Homelab Tracker

echo "🔒 Setting up Homelab Tracker for Zscaler environment..."
echo ""

# Set environment variables for SSL bypass
export PYTHONHTTPSVERIFY=0
export CURL_CA_BUNDLE=""
export REQUESTS_CA_BUNDLE=""
export SSL_VERIFY=false

# Check if .env exists and create if needed
if [ ! -f .env ]; then
    echo "Creating .env file from template..."
    cp .env.example .env
    echo "✓ Created .env file"
fi

echo "Choose setup method:"
echo "1) Local Python (recommended for development)"
echo "2) Docker (may require additional network configuration)"
echo ""
read -p "Enter choice (1 or 2): " choice

case $choice in
    1)
        echo "Setting up with local Python..."
        
        # Create virtual environment
        if [ ! -d "venv" ]; then
            echo "Creating virtual environment..."
            python3 -m venv venv
        fi
        
        echo "Activating virtual environment..."
        source venv/bin/activate
        
        echo "Installing dependencies with Zscaler-friendly settings..."
        pip install --trusted-host pypi.org --trusted-host pypi.python.org --trusted-host files.pythonhosted.org -r requirements-lite.txt
        
        echo "Initializing database..."
        export FLASK_APP=app.py
        export FLASK_ENV=development
        
        # Initialize database with proper Python path
        python -m flask db init 2>/dev/null || echo "Database already initialized"
        python -m flask db migrate -m "Initial migration" 2>/dev/null || echo "Migration exists or created"
        python -m flask db upgrade 2>/dev/null || echo "Database up to date"
        
        echo ""
        echo "🚀 Starting Flask development server..."
        echo "Access at: http://localhost:5000"
        echo "Press Ctrl+C to stop"
        echo ""
        python -m flask run --host=0.0.0.0 --port=5000
        ;;
    2)
        echo "Setting up with Docker..."
        echo "Using Zscaler-friendly Docker configuration..."
        docker-compose -f docker-compose.zscaler.yml up --build -d
        echo ""
        echo "⏳ Waiting for services to be ready..."
        sleep 5
        echo ""
        echo "Application started with Zscaler-friendly settings!"
        echo "Access at: http://localhost:5000"
        echo ""
        echo "To view logs: docker-compose -f docker-compose.zscaler.yml logs -f"
        echo "To stop: docker-compose -f docker-compose.zscaler.yml down"
        ;;
    *)
        echo "Invalid choice. Please run the script again."
        exit 1
        ;;
esac