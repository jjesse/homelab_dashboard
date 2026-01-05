#!/bin/bash

# GitLab setup script for Homelab Tracker
echo "🚀 Preparing Homelab Tracker for GitLab..."
echo ""

# Clean up any existing git repository
if [ -d ".git" ]; then
    echo "⚠️  Removing existing .git directory..."
    rm -rf .git
fi

# Remove development files that shouldn't be committed
echo "🧹 Cleaning up development files..."
rm -f homelab_simple.db
rm -rf venv/
rm -rf __pycache__/
rm -rf app/__pycache__/
rm -f .env

echo "✅ Cleanup complete!"
echo ""

# Initialize git repository
echo "📦 Initializing Git repository..."
git init

# Add all files
echo "📝 Adding files to git..."
git add .

# Create initial commit
echo "💾 Creating initial commit..."
git commit -m "Initial commit: Homelab Device Tracker

Features:
- Standalone Python app with zero dependencies
- Full Flask application with authentication
- Docker support for multi-platform deployment
- Corporate network (Zscaler) support
- Device management with categories and CSV export
- Responsive web interface

Ready for deployment!"

echo ""
echo "🎉 Git repository initialized successfully!"
echo ""
echo "Next steps:"
echo "1. Create a new project in your GitLab instance"
echo "2. Add the remote repository:"
echo "   git remote add origin <your-gitlab-url>/homelab_2.git"
echo "3. Push to GitLab:"
echo "   git push -u origin main"
echo ""
echo "📋 Project Summary:"
echo "- Standalone app: python3 simple_app.py"
echo "- Full Flask app: ./start.sh"
echo "- Corporate networks: ./start-zscaler.sh"
echo "- Docker: docker-compose up -d"
echo ""
echo "🔗 Don't forget to update the GitLab URL placeholders in README.md!"