#!/usr/bin/env python3
"""
Backup and restore functionality for the homelab database

Supports:
- JSON format (portable, database-agnostic, includes all tables)
- PostgreSQL native backup (pg_dump/pg_restore - faster, production use)
- Direct SQLite file backup (development/testing)
"""

import os
import sys
import json
import shutil
import subprocess
from datetime import datetime
from urllib.parse import urlparse
import argparse

# Add the project root to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app, db
from app.models import User, Device, Category, OperatingSystem

class DatabaseBackup:
    def __init__(self):
        self.app = create_app()
        self.db_url = self.app.config['SQLALCHEMY_DATABASE_URI']
        self.db_type = self._detect_database_type()
    
    def _detect_database_type(self):
        """Detect database type from connection string"""
        if self.db_url.startswith('postgresql'):
            return 'postgresql'
        elif self.db_url.startswith('sqlite'):
            return 'sqlite'
        else:
            return 'unknown'
    
    def backup_to_json(self, output_file=None):
        """Create a JSON backup of all data"""
        if not output_file:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = f"backup_homelab_{timestamp}.json"
        
        with self.app.app_context():
            try:
                print(f"Creating backup: {output_file}")
                
                # Collect all data
                backup_data = {
                    'backup_info': {
                        'created_at': datetime.now().isoformat(),
                        'timestamp': datetime.now().isoformat(),
                        'version': '3.0',
                        'description': 'Homelab Device Tracker Backup',
                        'database_type': self.db_type
                    },
                    'users': [],
                    'categories': [],
                    'operating_systems': [],
                    'devices': []
                }
                
                # Backup users
                users = User.query.all()
                for user in users:
                    backup_data['users'].append({
                        'id': user.id,
                        'username': user.username,
                        'email': user.email,
                        'password_hash': user.password_hash,
                        'is_admin': user.is_admin,
                        'created_at': user.created_at.isoformat() if user.created_at else None
                    })
                
                # Backup categories
                categories = Category.query.all()
                for category in categories:
                    backup_data['categories'].append({
                        'id': category.id,
                        'name': category.name,
                        'color': category.color,
                        'is_default': category.is_default,
                        'user_id': category.user_id,
                        'created_at': category.created_at.isoformat() if category.created_at else None
                    })
                
                # Backup operating systems
                operating_systems = OperatingSystem.query.all()
                for os_entry in operating_systems:
                    backup_data['operating_systems'].append({
                        'id': os_entry.id,
                        'name': os_entry.name,
                        'version': os_entry.version,
                        'family': os_entry.family,
                        'architecture': os_entry.architecture,
                        'is_custom': os_entry.is_custom,
                        'user_id': os_entry.user_id,
                        'created_at': os_entry.created_at.isoformat() if os_entry.created_at else None
                    })
                
                # Backup devices
                devices = Device.query.all()
                for device in devices:
                    backup_data['devices'].append({
                        'id': device.id,
                        'hostname': device.hostname,
                        'short_name': device.short_name,
                        'ip_address': device.ip_address,
                        'network_name': device.network_name,
                        'hypervisor': device.hypervisor,
                        'status': device.status,
                        'last_seen': device.last_seen.isoformat() if device.last_seen else None,
                        'notes': device.notes,
                        'os_id': device.os_id,  # Foreign key to OperatingSystem
                        'user_id': device.user_id,
                        'category_id': device.category_id,
                        'created_at': device.created_at.isoformat() if device.created_at else None,
                        'updated_at': device.updated_at.isoformat() if device.updated_at else None
                    })
                
                # Write to file
                with open(output_file, 'w', encoding='utf-8') as f:
                    json.dump(backup_data, f, indent=2, ensure_ascii=False)
                
                print(f"✅ JSON backup completed successfully!")
                print(f"  📁 File: {output_file}")
                print(f"  🗄️  Database Type: {self.db_type}")
                print(f"  👥 Users: {len(backup_data['users'])}")
                print(f"  🏷️  Categories: {len(backup_data['categories'])}")
                print(f"  🖥️  Operating Systems: {len(backup_data['operating_systems'])}")
                print(f"  💻 Devices: {len(backup_data['devices'])}")
                
                return output_file
                
            except Exception as e:
                print(f"❌ Backup failed: {e}")
                return None
    
    def backup_postgresql(self, output_file=None):
        """Create a native PostgreSQL backup using pg_dump"""
        if self.db_type != 'postgresql':
            print(f"❌ PostgreSQL backup only supported for PostgreSQL databases (current: {self.db_type})")
            return None
        
        if not output_file:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = f"backup_postgresql_{timestamp}.dump"
        
        try:
            # Check if pg_dump is available
            result = subprocess.run(['which', 'pg_dump'], capture_output=True, text=True)
            if result.returncode != 0:
                print("❌ pg_dump not found. Install PostgreSQL client tools:")
                print("   Ubuntu/Debian: sudo apt-get install postgresql-client")
                print("   macOS: brew install postgresql")
                return None
            
            print(f"Creating PostgreSQL native backup: {output_file}")
            
            # Parse database URL for pg_dump
            parsed = urlparse(self.db_url)
            
            # Set environment variables for pg_dump
            env = os.environ.copy()
            env['PGPASSWORD'] = parsed.password or ''
            
            # Build pg_dump command
            # -Fc = custom format (compressed, allows selective restore)
            # -v = verbose
            # -f = output file
            cmd = [
                'pg_dump',
                '-Fc',  # Custom format
                '-v',   # Verbose
                '-h', parsed.hostname or 'localhost',
                '-p', str(parsed.port or 5432),
                '-U', parsed.username or 'postgres',
                '-d', parsed.path.lstrip('/'),
                '-f', output_file
            ]
            
            # Run pg_dump
            result = subprocess.run(cmd, env=env, capture_output=True, text=True)
            
            if result.returncode == 0:
                file_size = os.path.getsize(output_file)
                print(f"✅ PostgreSQL backup completed successfully!")
                print(f"  📁 File: {output_file}")
                print(f"  📊 Size: {file_size / 1024 / 1024:.2f} MB")
                print(f"  🗄️  Format: Custom (compressed)")
                return output_file
            else:
                print(f"❌ pg_dump failed: {result.stderr}")
                return None
                
        except Exception as e:
            print(f"❌ PostgreSQL backup failed: {e}")
            return None
    
    def backup_database_file(self, output_file=None):
        """Create a direct copy of the SQLite database file"""
        if not output_file:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = f"backup_database_{timestamp}.db"
        
        try:
            # Find the database file
            db_path = self.app.config['SQLALCHEMY_DATABASE_URI']
            if db_path.startswith('sqlite:///'):
                db_file = db_path.replace('sqlite:///', '')
                if os.path.exists(db_file):
                    shutil.copy2(db_file, output_file)
                    print(f"✅ Database file backup completed: {output_file}")
                    return output_file
                else:
                    print(f"❌ Database file not found: {db_file}")
            else:
                print("❌ Direct file backup only supported for SQLite databases")
                
        except Exception as e:
            print(f"❌ Database file backup failed: {e}")
            
        return None
    
    def restore_postgresql(self, backup_file):
        """Restore a PostgreSQL database from pg_dump backup"""
        if self.db_type != 'postgresql':
            print(f"❌ PostgreSQL restore only supported for PostgreSQL databases (current: {self.db_type})")
            return False
        
        if not os.path.exists(backup_file):
            print(f"❌ Backup file not found: {backup_file}")
            return False
        
        try:
            # Check if pg_restore is available
            result = subprocess.run(['which', 'pg_restore'], capture_output=True, text=True)
            if result.returncode != 0:
                print("❌ pg_restore not found. Install PostgreSQL client tools:")
                print("   Ubuntu/Debian: sudo apt-get install postgresql-client")
                print("   macOS: brew install postgresql")
                return False
            
            print(f"⚠️  WARNING: This will DELETE all existing data in the database!")
            
            if self.app.config.get('TESTING'):
                confirmed = True
            else:
                response = input("Continue? (yes/no): ")
                confirmed = response.lower() == 'yes'
            
            if not confirmed:
                print("Restore cancelled")
                return False
            
            print(f"Restoring PostgreSQL database from: {backup_file}")
            
            # Parse database URL
            parsed = urlparse(self.db_url)
            
            # Set environment variables
            env = os.environ.copy()
            env['PGPASSWORD'] = parsed.password or ''
            
            # Build pg_restore command
            # -c = clean (drop objects before recreating)
            # -v = verbose
            # -d = database name
            cmd = [
                'pg_restore',
                '-c',  # Clean before restore
                '-v',  # Verbose
                '-h', parsed.hostname or 'localhost',
                '-p', str(parsed.port or 5432),
                '-U', parsed.username or 'postgres',
                '-d', parsed.path.lstrip('/'),
                backup_file
            ]
            
            # Run pg_restore
            result = subprocess.run(cmd, env=env, capture_output=True, text=True)
            
            # Note: pg_restore may return non-zero even on success if objects don't exist for -c
            # Check for actual errors in stderr
            if "error:" not in result.stderr.lower() or result.returncode == 0:
                print(f"✅ PostgreSQL restore completed successfully!")
                return True
            else:
                print(f"❌ pg_restore encountered errors: {result.stderr}")
                return False
                
        except Exception as e:
            print(f"❌ PostgreSQL restore failed: {e}")
            return False
    
    def restore_from_json(self, backup_file):
        """Restore data from JSON backup"""
        if not os.path.exists(backup_file):
            print(f"❌ Backup file not found: {backup_file}")
            return False
        
        with self.app.app_context():
            try:
                print(f"Restoring from backup: {backup_file}")
                
                with open(backup_file, 'r', encoding='utf-8') as f:
                    backup_data = json.load(f)
                
                # Validate backup format
                if 'backup_info' not in backup_data:
                    print("❌ Invalid backup format")
                    return False
                
                print(f"Backup created: {backup_data['backup_info']['created_at']}")
                
                # Clear existing data (be careful!) - auto-confirm in testing
                if self.app.config.get('TESTING'):
                    confirmed = True
                else:
                    response = input("⚠️  This will DELETE all existing data. Continue? (yes/no): ")
                    confirmed = response.lower() == 'yes'
                
                if not confirmed:
                    print("Restore cancelled")
                    return False
                
                # Delete existing data (in correct order to respect foreign keys)
                Device.query.delete()
                OperatingSystem.query.filter_by(is_custom=True).delete()  # Keep default OS entries
                Category.query.filter_by(is_default=False).delete()  # Keep default categories
                User.query.delete()
                db.session.commit()
                
                # Restore users
                for user_data in backup_data.get('users', []):
                    user = User(
                        username=user_data['username'],
                        email=user_data['email'],
                        password_hash=user_data['password_hash'],
                        is_admin=user_data.get('is_admin', False)
                    )
                    if user_data.get('created_at'):
                        user.created_at = datetime.fromisoformat(user_data['created_at'])
                    db.session.add(user)
                
                db.session.commit()
                print(f"  ✓ Restored {len(backup_data.get('users', []))} users")
                
                # Restore categories (skip defaults if they exist)
                category_count = 0
                for cat_data in backup_data.get('categories', []):
                    if not cat_data['is_default']:  # Only restore user categories
                        category = Category(
                            name=cat_data['name'],
                            color=cat_data['color'],
                            is_default=cat_data['is_default'],
                            user_id=cat_data['user_id']
                        )
                        if cat_data.get('created_at'):
                            category.created_at = datetime.fromisoformat(cat_data['created_at'])
                        db.session.add(category)
                        category_count += 1
                
                db.session.commit()
                print(f"  ✓ Restored {category_count} custom categories")
                
                # Restore operating systems (skip defaults if they exist)
                os_count = 0
                for os_data in backup_data.get('operating_systems', []):
                    if os_data.get('is_custom', False):  # Only restore custom OS entries
                        os_entry = OperatingSystem(
                            name=os_data['name'],
                            version=os_data.get('version'),
                            family=os_data.get('family'),
                            architecture=os_data.get('architecture'),
                            is_custom=os_data['is_custom'],
                            user_id=os_data.get('user_id')
                        )
                        if os_data.get('created_at'):
                            os_entry.created_at = datetime.fromisoformat(os_data['created_at'])
                        db.session.add(os_entry)
                        os_count += 1
                
                db.session.commit()
                print(f"  ✓ Restored {os_count} custom operating systems")
                
                # Restore devices
                for device_data in backup_data.get('devices', []):
                    device = Device(
                        hostname=device_data['hostname'],
                        short_name=device_data['short_name'],
                        ip_address=device_data['ip_address'],
                        network_name=device_data['network_name'],
                        hypervisor=device_data['hypervisor'],
                        status=device_data.get('status', 'unknown'),
                        notes=device_data['notes'],
                        os_id=device_data.get('os_id'),  # Foreign key to OperatingSystem
                        user_id=device_data['user_id'],
                        category_id=device_data['category_id']
                    )
                    
                    if device_data['last_seen']:
                        device.last_seen = datetime.fromisoformat(device_data['last_seen'])
                    if device_data['created_at']:
                        device.created_at = datetime.fromisoformat(device_data['created_at'])
                    if device_data['updated_at']:
                        device.updated_at = datetime.fromisoformat(device_data['updated_at'])
                    
                    db.session.add(device)
                
                db.session.commit()
                
                print("✅ Restore completed successfully!")
                return True
                
            except Exception as e:
                print(f"❌ Restore failed: {e}")
                db.session.rollback()
                return False

def main():
    parser = argparse.ArgumentParser(
        description='Backup and restore homelab database',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # JSON backup (portable, all databases)
  python3 backup_restore.py backup --format json
  
  # PostgreSQL native backup (faster, production use)
  python3 backup_restore.py backup --format postgresql
  
  # SQLite file backup
  python3 backup_restore.py backup --format sqlite-file
  
  # Restore from JSON
  python3 backup_restore.py restore --file backup_homelab_20240101_120000.json
  
  # Restore from PostgreSQL dump
  python3 backup_restore.py restore --file backup_postgresql_20240101_120000.dump --format postgresql
        """
    )
    parser.add_argument('action', choices=['backup', 'restore'], 
                       help='Action to perform')
    parser.add_argument('--file', '-f', help='Backup/restore file path')
    parser.add_argument('--format', choices=['json', 'postgresql', 'sqlite-file'], 
                       default='json',
                       help='Backup format (default: json)')
    
    args = parser.parse_args()
    
    backup_manager = DatabaseBackup()
    
    if args.action == 'backup':
        if args.format == 'json':
            result = backup_manager.backup_to_json(args.file)
        elif args.format == 'postgresql':
            result = backup_manager.backup_postgresql(args.file)
        elif args.format == 'sqlite-file':
            result = backup_manager.backup_database_file(args.file)
        
        if result:
            print(f"\n💾 Backup saved to: {result}")
            sys.exit(0)
        else:
            print("\n❌ Backup failed")
            sys.exit(1)
            
    elif args.action == 'restore':
        if not args.file:
            print("❌ Restore requires --file parameter")
            sys.exit(1)
        
        # Auto-detect format from file extension if not specified
        if args.format == 'json' or args.file.endswith('.json'):
            success = backup_manager.restore_from_json(args.file)
        elif args.format == 'postgresql' or args.file.endswith('.dump'):
            success = backup_manager.restore_postgresql(args.file)
        else:
            print(f"❌ Cannot determine restore format. Use --format parameter.")
            sys.exit(1)
        
        if success:
            print("\n✅ Restore completed successfully!")
            sys.exit(0)
        else:
            print("\n❌ Restore failed")
            sys.exit(1)

if __name__ == '__main__':
    main()