#!/bin/bash

# Homelab Tracker - Quick Start Script

echo "========================================"
echo "    Homelab Device Tracker Setup"
echo "========================================"
echo ""

# Check if .env exists
if [ ! -f .env ]; then
    echo "Creating .env file from template..."
    cp .env.example .env
    echo "✓ Created .env file"
    echo ""
    echo "⚠️  Please edit .env file with your configuration!"
    echo ""
else
    echo "✓ .env file exists"
fi

# Detect Zscaler or corporate proxy
ZSCALER_DETECTED=false
if command -v netstat &> /dev/null; then
    if netstat -an 2>/dev/null | grep -q ":9443\|:9400" || pgrep -f "zscaler\|Zscaler" &> /dev/null; then
        ZSCALER_DETECTED=true
        echo "🔒 Zscaler/Corporate proxy detected"
    fi
fi

# Check if Docker is available
if command -v docker &> /dev/null && command -v docker-compose &> /dev/null; then
    echo "✓ Docker and Docker Compose are available"
    echo ""
    echo "Choose startup method:"
    echo "1) Development mode (with live reload)"
    if [ "$ZSCALER_DETECTED" = true ]; then
        echo "2) Development mode (Zscaler-friendly)"
        echo "3) Production mode (optimized)"
    else
        echo "2) Production mode (optimized)"
    fi
    echo ""
    read -p "Enter choice: " choice

    case $choice in
        1)
            echo "Starting in development mode..."
            echo "Building and starting containers..."
            docker-compose -f docker-compose.dev.yml up --build -d
            echo ""
            echo "⏳ Waiting for PostgreSQL to be ready..."
            sleep 5
            docker-compose -f docker-compose.dev.yml exec db pg_isready -U homelab_user 2>/dev/null
            if [ $? -eq 0 ]; then
                echo "✅ PostgreSQL is ready"
            else
                echo "⚠️  PostgreSQL may still be initializing..."
            fi
            echo ""
            echo "Application started in development mode!"
            echo "Access at: http://localhost:5000"
            echo ""
            echo "To view logs: docker-compose -f docker-compose.dev.yml logs -f"
            echo "To stop: docker-compose -f docker-compose.dev.yml down"
            ;;
        2)
            if [ "$ZSCALER_DETECTED" = true ]; then
                echo "Starting in Zscaler-friendly development mode..."
                docker-compose -f docker-compose.zscaler.yml up --build -d
                echo ""
                echo "⏳ Waiting for services to be ready..."
                sleep 5
                echo ""
                echo "Application started in Zscaler-friendly mode!"
                echo "Access at: http://localhost:5000"
                echo ""
                echo "To view logs: docker-compose -f docker-compose.zscaler.yml logs -f"
                echo "To stop: docker-compose -f docker-compose.zscaler.yml down"
            else
                echo "Starting in production mode..."
                docker-compose up --build -d
                echo ""
                echo "⏳ Waiting for PostgreSQL to be ready..."
                sleep 5
                docker-compose exec db pg_isready -U homelab_user 2>/dev/null
                if [ $? -eq 0 ]; then
                    echo "✅ PostgreSQL is ready"
                else
                    echo "⚠️  PostgreSQL may still be initializing..."
                fi
                echo ""
                echo "Application started in production mode!"
                echo "Access at: http://localhost:5000"
                echo ""
                echo "To view logs: docker-compose logs -f"
                echo "To stop: docker-compose down"
            fi
            ;;
        3)
            if [ "$ZSCALER_DETECTED" = true ]; then
                echo "Starting in production mode..."
                docker-compose up --build -d
                echo ""
                echo "⏳ Waiting for PostgreSQL to be ready..."
                sleep 5
                docker-compose exec db pg_isready -U homelab_user 2>/dev/null
                if [ $? -eq 0 ]; then
                    echo "✅ PostgreSQL is ready"
                else
                    echo "⚠️  PostgreSQL may still be initializing..."
                fi
                echo ""
                echo "Application started in production mode!"
                echo "Access at: http://localhost:5000"
                echo ""
                echo "To view logs: docker-compose logs -f"
                echo "To stop: docker-compose down"
            else
                echo "Invalid choice. Please run the script again."
                exit 1
            fi
            ;;
        *)
            echo "Invalid choice. Please run the script again."
            exit 1
            ;;
    esac
else
    echo "Docker not found. Starting with local Python..."
    echo ""
    
    # Check Python
    if command -v python3 &> /dev/null; then
        echo "✓ Python 3 found"
        
        # Create virtual environment if it doesn't exist
        if [ ! -d "venv" ]; then
            echo "Creating virtual environment..."
            python3 -m venv venv
        fi
        
        echo "Activating virtual environment..."
        source venv/bin/activate
        
        echo "Installing dependencies..."
        if [ "$ZSCALER_DETECTED" = true ]; then
            echo "🔒 Using Zscaler-friendly pip settings..."
            pip install --trusted-host pypi.org --trusted-host pypi.python.org --trusted-host files.pythonhosted.org -r requirements-lite.txt
        else
            pip install -r requirements-lite.txt
        fi
        
        echo "Initializing database..."
        export FLASK_APP=app.py
        export FLASK_ENV=development
        
        # Set SSL settings for Zscaler
        if [ "$ZSCALER_DETECTED" = true ]; then
            export PYTHONHTTPSVERIFY=0
            export CURL_CA_BUNDLE=""
            export REQUESTS_CA_BUNDLE=""
        fi
        
        # Initialize database
        ./init_db.sh
        
        echo ""
        echo "Starting Flask development server..."
        echo "Access at: http://localhost:5000"
        echo ""
        flask run --host=0.0.0.0 --port=5000
    else
        echo "❌ Python 3 not found. Please install Python 3 or Docker."
        exit 1
    fi
fi