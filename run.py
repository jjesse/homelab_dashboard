import os
import sys
import time
from sqlalchemy import text

from app import create_app, db
from app.models import User, Device, Category
from app.utils import create_default_categories, create_default_operating_systems

app = create_app()

def wait_for_postgresql(max_retries=30, retry_interval=2):
    """Wait for PostgreSQL to become available"""
    database_url = app.config['SQLALCHEMY_DATABASE_URI']
    
    # Only check if using PostgreSQL
    if not database_url.startswith('postgresql'):
        return True
    
    print("⏳ Waiting for PostgreSQL to become available...")
    
    for attempt in range(1, max_retries + 1):
        try:
            with app.app_context():
                # Try a simple query
                db.session.execute(text('SELECT 1'))
                print(f"✅ PostgreSQL connection established (attempt {attempt})")
                return True
        except Exception as e:
            if attempt < max_retries:
                print(f"⏳ PostgreSQL not ready yet (attempt {attempt}/{max_retries}), retrying in {retry_interval}s...")
                time.sleep(retry_interval)
            else:
                print(f"❌ Failed to connect to PostgreSQL after {max_retries} attempts")
                print(f"   Error: {e}")
                print(f"   Database URL: {database_url.split('@')[1] if '@' in database_url else 'unknown'}")
                return False
    
    return False

# Wait for database before initializing
if not wait_for_postgresql():
    print("\n❌ Cannot start application without database connection")
    print("💡 Check that PostgreSQL is running and DATABASE_URL is correct")
    sys.exit(1)

# Create tables and default categories on startup
with app.app_context():
    db.create_all()
    create_default_categories()
    create_default_operating_systems()
    print("✅ Database initialized successfully")

@app.shell_context_processor
def make_shell_context():
    """Add database models to shell context"""
    return {'db': db, 'User': User, 'Device': Device, 'Category': Category}

if __name__ == '__main__':
    print(f"\n🚀 Starting Homelab Device Tracker on port 5001")
    print(f"🗄️  Database: {app.config['SQLALCHEMY_DATABASE_URI'].split('@')[1] if '@' in app.config['SQLALCHEMY_DATABASE_URI'] else 'SQLite'}")
    print(f"📍 Access at: http://localhost:5001\n")
    app.run(debug=True, host='0.0.0.0', port=5001)