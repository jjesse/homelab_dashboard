#!/bin/bash

# Homelab Tracker - Stop Script

echo "========================================"
echo "    Stopping Homelab Device Tracker"
echo "========================================"

echo "🛑 Stopping homelab application..."
docker compose -f docker-compose.dev.yml down

echo "✅ Application stopped successfully!"
echo ""
echo "📖 Other useful stop commands:"
echo "   Full cleanup:     ./stop.sh --cleanup"
echo "   Stop all Docker:  docker stop \$(docker ps -q)"
echo "   Restart app:      ./start-simple.sh"
echo ""

# Check for cleanup flag
if [ "$1" == "--cleanup" ] || [ "$1" == "-c" ]; then
    echo "🧹 Running full cleanup..."
    
    # Remove orphaned containers
    echo "   - Removing orphaned containers..."
    docker container prune -f
    
    # Remove unused images (keep recent ones)
    echo "   - Removing old unused images..."
    docker image prune -f
    
    # Remove unused volumes (be careful with this)
    read -p "   - Remove unused volumes? This will delete unused data! (y/N): " confirm
    if [[ $confirm =~ ^[Yy]$ ]]; then
        docker volume prune -f
        echo "   ✅ Volumes cleaned"
    else
        echo "   ⏭️  Volumes preserved"
    fi
    
    echo "🎉 Cleanup complete!"
fi