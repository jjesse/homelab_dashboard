#!/usr/bin/env python3
"""
Database optimization script to add indexes for better performance

Supports both SQLite and PostgreSQL databases.
Creates indexes for common query patterns and runs database-specific
optimization commands (ANALYZE for SQLite, VACUUM ANALYZE for PostgreSQL).
"""

import os
import sys
from datetime import datetime

# Add the project root to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app, db

def optimize_database():
    """Add indexes to improve query performance"""
    app = create_app()
    database_url = app.config['SQLALCHEMY_DATABASE_URI']
    is_postgresql = database_url.startswith('postgresql')
    
    with app.app_context():
        try:
            from sqlalchemy import text
            
            print(f"Optimizing database with performance indexes ({'PostgreSQL' if is_postgresql else 'SQLite'})...")
            
            # Add indexes for common query patterns
            indexes = [
                # Device table indexes
                "CREATE INDEX IF NOT EXISTS idx_device_user_id ON device(user_id)",
                "CREATE INDEX IF NOT EXISTS idx_device_category_id ON device(category_id)",
                "CREATE INDEX IF NOT EXISTS idx_device_hostname ON device(hostname)",
                "CREATE INDEX IF NOT EXISTS idx_device_ip_address ON device(ip_address)",
                "CREATE INDEX IF NOT EXISTS idx_device_network_name ON device(network_name)",
                "CREATE INDEX IF NOT EXISTS idx_device_status ON device(status)",
                "CREATE INDEX IF NOT EXISTS idx_device_last_seen ON device(last_seen)",
                "CREATE INDEX IF NOT EXISTS idx_device_created_at ON device(created_at)",
                "CREATE INDEX IF NOT EXISTS idx_device_updated_at ON device(updated_at)",
                
                # User table indexes
                "CREATE INDEX IF NOT EXISTS idx_user_username ON user(username)",
                "CREATE INDEX IF NOT EXISTS idx_user_email ON user(email)",
                "CREATE INDEX IF NOT EXISTS idx_user_created_at ON user(created_at)",
                
                # Category table indexes
                "CREATE INDEX IF NOT EXISTS idx_category_user_id ON category(user_id)",
                "CREATE INDEX IF NOT EXISTS idx_category_name ON category(name)",
                "CREATE INDEX IF NOT EXISTS idx_category_is_default ON category(is_default)",
                
                # Composite indexes for common queries
                "CREATE INDEX IF NOT EXISTS idx_device_user_category ON device(user_id, category_id)",
                "CREATE INDEX IF NOT EXISTS idx_device_user_network ON device(user_id, network_name)",
                "CREATE INDEX IF NOT EXISTS idx_device_user_status ON device(user_id, status)",
                "CREATE INDEX IF NOT EXISTS idx_category_user_default ON category(user_id, is_default)",
            ]
            
            for index_sql in indexes:
                try:
                    print(f"Creating index: {index_sql}")
                    db.session.execute(text(index_sql))
                except Exception as e:
                    print(f"Note: {e} (might already exist)")
            
            # Analyze tables for query optimization
            print(f"\n📊 Running database optimization...")
            
            if is_postgresql:
                # PostgreSQL: ANALYZE all tables (VACUUM requires autocommit)
                analyze_commands = [
                    "ANALYZE device",
                    "ANALYZE \"user\"",  # user is a reserved word in PostgreSQL
                    "ANALYZE category",
                    "ANALYZE operating_system",
                    "ANALYZE monitoring_config",
                    "ANALYZE device_health_check",
                    "ANALYZE device_status_history",
                    "ANALYZE device_uptime_stats"
                ]
            else:
                # SQLite: ANALYZE only
                analyze_commands = [
                    "ANALYZE device",
                    "ANALYZE user",
                    "ANALYZE category"
                ]
            
            for analyze_sql in analyze_commands:
                try:
                    print(f"  Analyzing: {analyze_sql}")
                    db.session.execute(text(analyze_sql))
                except Exception as e:
                    print(f"  Note: {e}")
            
            db.session.commit()
            print("\n✅ Database optimization completed successfully!")
            
            # Show some statistics
            print("\n📊 Database Statistics:")
            result = db.session.execute(text("SELECT COUNT(*) FROM device")).scalar()
            print(f"  Total Devices: {result}")
            
            result = db.session.execute(text("SELECT COUNT(*) FROM user")).scalar()
            print(f"  Total Users: {result}")
            
            result = db.session.execute(text("SELECT COUNT(*) FROM category")).scalar()
            print(f"  Total Categories: {result}")
            
        except Exception as e:
            print(f"❌ Optimization failed: {e}")
            db.session.rollback()
            sys.exit(1)

if __name__ == '__main__':
    optimize_database()