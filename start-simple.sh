#!/bin/bash

# Homelab Tracker - Simple Production Start Script

set -e  # Exit on any error

echo "========================================"
echo "    Homelab Device Tracker"
echo "========================================"

# Check if .env exists
if [ ! -f .env ]; then
    echo "Creating .env file from template..."
    cp .env.example .env
    echo "✅ Created .env file"
    echo ""
    echo "⚠️  Edit .env file with your settings before continuing!"
    echo "Press Enter when ready..."
    read
fi

# Stop any existing containers
echo "🧹 Stopping existing containers..."
docker compose -f docker-compose.dev.yml down 2>/dev/null || true

# Build and start
echo "🔨 Building and starting application..."
docker compose -f docker-compose.dev.yml up -d --build

# Wait for container to be ready
echo "⏳ Waiting for application to start..."
sleep 5

# Run migrations
echo "📊 Running database migrations..."
if docker exec homelab-2-web-1 bash -c "cd /app && flask db upgrade" 2>/dev/null; then
    echo "✅ Migrations completed"
else
    echo "⚠️  Migration failed or already up-to-date"
fi

# Check if app is responding
echo "🔍 Testing application..."
if curl -s http://localhost:5000 >/dev/null; then
    echo "✅ Application is running!"
    echo ""
    echo "🌐 Access your homelab tracker at: http://192.168.20.3:5000"
    echo "📋 Local access: http://localhost:5000"
    echo ""
    echo "📖 Useful commands:"
    echo "   View logs: docker compose -f docker-compose.dev.yml logs -f"
    echo "   Stop app:  docker compose -f docker-compose.dev.yml down"
    echo "   Restart:   ./start-simple.sh"
else
    echo "❌ Application not responding. Check logs:"
    echo "   docker compose -f docker-compose.dev.yml logs"
fi