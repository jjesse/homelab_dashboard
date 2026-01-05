#!/bin/bash

# Initialize database script for Homelab Tracker
# Supports both SQLite and PostgreSQL databases

echo "========================================"
echo "  Homelab Tracker Database Setup"
echo "========================================"
echo ""

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo "📝 Creating .env file from template..."
    cp .env.example .env
    echo "⚠️  Please edit .env file with your configuration!"
    echo ""
    echo "For PostgreSQL (recommended):"
    echo "  DATABASE_URL=postgresql://user:password@host:5432/dbname"
    echo ""
    echo "For SQLite (development only):"
    echo "  DATABASE_URL=sqlite:///data/homelab.db"
    echo ""
fi

# Load environment variables
if [ -f .env ]; then
    export $(cat .env | grep -v '^#' | xargs)
fi

# Create necessary directories
mkdir -p data uploads migrations/versions

# Check database type and connection
if [[ "$DATABASE_URL" == postgresql* ]]; then
    echo "🗄️  Database Type: PostgreSQL"
    
    # Extract connection details
    DB_HOST=$(echo $DATABASE_URL | sed -n 's|.*@\([^:]*\):.*|\1|p')
    DB_PORT=$(echo $DATABASE_URL | sed -n 's|.*:\([0-9]*\)/.*|\1|p')
    
    if [ ! -z "$DB_HOST" ]; then
        echo "   Host: $DB_HOST:${DB_PORT:-5432}"
        
        # Wait for PostgreSQL if running in Docker
        if [ "$DB_HOST" = "db" ] || [ "$DB_HOST" = "postgres" ]; then
            echo "   ⏳ Waiting for PostgreSQL to be ready..."
            for i in {1..30}; do
                if command -v pg_isready &> /dev/null; then
                    if pg_isready -h $DB_HOST -p ${DB_PORT:-5432} 2>/dev/null; then
                        echo "   ✅ PostgreSQL is ready"
                        break
                    fi
                fi
                if [ $i -eq 30 ]; then
                    echo "   ⚠️  PostgreSQL may not be ready yet"
                fi
                sleep 1
            done
        fi
    fi
else
    echo "🗄️  Database Type: SQLite"
    echo "   📁 Database file: ${DATABASE_URL:-data/homelab.db}"
fi
echo ""

# Initialize Flask-Migrate if not already done
if [ ! -d "migrations" ]; then
    echo "Initializing database migrations..."
    export FLASK_APP=app.py
    flask db init
fi

# Create migration
echo "Creating initial migration..."
flask db migrate -m "Initial migration - users, devices, categories"

# Apply migration
echo "Applying database migration..."
flask db upgrade

echo "Database initialization complete!"
echo ""
echo "To start the application:"
echo "  Development: flask run"
echo "  Production:  docker-compose up -d"
echo ""
echo "Default application URL: http://localhost:5000"