#!/usr/bin/env python3
"""
Database migration script to add status and last_seen fields to Device model

⚠️  NOTE: This script is deprecated for v3.0.0+
   Use Flask-Migrate (Alembic) for all database schema changes:
   - flask db migrate -m "description"
   - flask db upgrade
   
   This script remains for backward compatibility with older deployments.
"""

import os
import sys
from datetime import datetime

# Add the project root to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app, db

def migrate_database():
    """Add new columns to the device table"""
    app = create_app()
    database_url = app.config['SQLALCHEMY_DATABASE_URI']
    is_postgresql = database_url.startswith('postgresql')
    
    with app.app_context():
        try:
            # Check if columns already exist using SQLAlchemy inspector (database-agnostic)
            from sqlalchemy import text, inspect
            inspector = inspect(db.engine)
            columns = [col['name'] for col in inspector.get_columns('device')]
            
            migrations_needed = []
            
            if 'status' not in columns:
                migrations_needed.append("ALTER TABLE device ADD COLUMN status VARCHAR(20) DEFAULT 'unknown'")
                
            if 'last_seen' not in columns:
                # Use appropriate timestamp type for each database
                if is_postgresql:
                    migrations_needed.append("ALTER TABLE device ADD COLUMN last_seen TIMESTAMP")
                else:
                    migrations_needed.append("ALTER TABLE device ADD COLUMN last_seen DATETIME")
            
            if migrations_needed:
                print(f"Applying database migrations ({'PostgreSQL' if is_postgresql else 'SQLite'})...")
                for migration in migrations_needed:
                    print(f"Executing: {migration}")
                    db.session.execute(text(migration))
                
                # Update existing devices with default status
                if 'status' not in columns:
                    print("Setting default status for existing devices...")
                    db.session.execute(text("UPDATE device SET status = 'unknown' WHERE status IS NULL"))
                
                db.session.commit()
                print("✅ Database migration completed successfully!")
            else:
                print("✅ Database is already up to date - no migration needed")
                
        except Exception as e:
            print(f"❌ Migration failed: {e}")
            db.session.rollback()
            sys.exit(1)

if __name__ == '__main__':
    migrate_database()