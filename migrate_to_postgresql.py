#!/usr/bin/env python3
"""
SQLite to PostgreSQL Data Migration Script
Version: 3.0.0
Purpose: Migrate all data from SQLite database to PostgreSQL

Usage:
    python3 migrate_to_postgresql.py [--source SOURCE_DB] [--target TARGET_DB] [--dry-run]
    
Examples:
    # Migrate using environment DATABASE_URL
    python3 migrate_to_postgresql.py
    
    # Specify custom source and target
    python3 migrate_to_postgresql.py --source sqlite:///data/homelab.db --target postgresql://user:pass@host/db
    
    # Dry run (test without committing)
    python3 migrate_to_postgresql.py --dry-run
"""

import argparse
import sys
import os
from datetime import datetime
from sqlalchemy import create_engine, MetaData, Table, select, inspect
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import SQLAlchemyError

# Color codes for terminal output
class Colors:
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BLUE = '\033[94m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

def print_success(message):
    print(f"{Colors.GREEN}✓{Colors.ENDC} {message}")

def print_info(message):
    print(f"{Colors.BLUE}ℹ{Colors.ENDC} {message}")

def print_warning(message):
    print(f"{Colors.YELLOW}⚠{Colors.ENDC} {message}")

def print_error(message):
    print(f"{Colors.RED}✗{Colors.ENDC} {message}")

def print_header(message):
    print(f"\n{Colors.BOLD}{message}{Colors.ENDC}")
    print("=" * 70)

class DatabaseMigrator:
    def __init__(self, source_url, target_url, dry_run=False):
        self.source_url = source_url
        self.target_url = target_url
        self.dry_run = dry_run
        self.source_engine = None
        self.target_engine = None
        self.migration_stats = {}
        
    def connect(self):
        """Establish connections to source and target databases"""
        print_header("Connecting to Databases")
        
        try:
            print_info(f"Source: {self.source_url.split('@')[0].split('://')[0]}://...")
            self.source_engine = create_engine(self.source_url)
            self.source_session = sessionmaker(bind=self.source_engine)()
            print_success("Connected to source database")
        except Exception as e:
            print_error(f"Failed to connect to source database: {e}")
            return False
        
        try:
            print_info(f"Target: {self.target_url.split('@')[0].split('://')[0]}://...")
            self.target_engine = create_engine(self.target_url)
            self.target_session = sessionmaker(bind=self.target_engine)()
            print_success("Connected to target database")
        except Exception as e:
            print_error(f"Failed to connect to target database: {e}")
            return False
        
        return True
    
    def verify_schema(self):
        """Verify target database has the correct schema"""
        print_header("Verifying Target Schema")
        
        inspector = inspect(self.target_engine)
        tables = inspector.get_table_names()
        
        required_tables = [
            'user', 'device', 'category', 'operating_system',
            'monitoring_config', 'device_health_check', 
            'device_status_history', 'device_uptime_stats',
            'alembic_version'
        ]
        
        missing_tables = [t for t in required_tables if t not in tables]
        
        if missing_tables:
            print_error(f"Missing tables: {', '.join(missing_tables)}")
            print_warning("Run 'flask db upgrade' on target database first!")
            return False
        
        print_success(f"All required tables present ({len(tables)} total)")
        return True
    
    def get_table_order(self):
        """Return tables in dependency order for migration"""
        # Order matters due to foreign key constraints
        return [
            'user',
            'category',
            'operating_system',
            'device',
            'monitoring_config',
            'device_health_check',
            'device_status_history',
            'device_uptime_stats'
        ]
    
    def migrate_table(self, table_name):
        """Migrate data from one table"""
        print_info(f"Migrating table: {table_name}")
        
        # Get table metadata
        source_meta = MetaData()
        source_meta.reflect(bind=self.source_engine)
        source_table = source_meta.tables[table_name]
        
        target_meta = MetaData()
        target_meta.reflect(bind=self.target_engine)
        target_table = target_meta.tables[table_name]
        
        # Count source rows
        count_query = select(source_table)
        source_count = len(self.source_session.execute(count_query).fetchall())
        
        if source_count == 0:
            print_warning(f"  No data in {table_name}")
            self.migration_stats[table_name] = {'rows': 0, 'status': 'empty'}
            return True
        
        print_info(f"  Found {source_count} rows to migrate")
        
        # Check if target already has data
        target_count_query = select(target_table)
        target_count = len(self.target_session.execute(target_count_query).fetchall())
        
        if target_count > 0:
            print_warning(f"  Target table already has {target_count} rows")
            if not self.dry_run:
                response = input(f"  Clear existing data in {table_name}? (yes/no): ")
                if response.lower() == 'yes':
                    self.target_session.execute(target_table.delete())
                    self.target_session.commit()
                    print_success(f"  Cleared {target_count} existing rows")
                else:
                    print_warning(f"  Skipping {table_name}")
                    self.migration_stats[table_name] = {'rows': 0, 'status': 'skipped'}
                    return True
        
        # Migrate data
        try:
            select_stmt = select(source_table)
            source_data = self.source_session.execute(select_stmt).fetchall()
            
            # Convert to dictionaries
            column_names = source_table.columns.keys()
            rows_to_insert = []
            
            for row in source_data:
                row_dict = {}
                for i, col_name in enumerate(column_names):
                    row_dict[col_name] = row[i]
                rows_to_insert.append(row_dict)
            
            if not self.dry_run:
                # Bulk insert
                self.target_session.execute(target_table.insert(), rows_to_insert)
                self.target_session.commit()
                print_success(f"  Migrated {len(rows_to_insert)} rows")
            else:
                print_info(f"  [DRY RUN] Would migrate {len(rows_to_insert)} rows")
            
            self.migration_stats[table_name] = {
                'rows': len(rows_to_insert),
                'status': 'success' if not self.dry_run else 'dry-run'
            }
            return True
            
        except Exception as e:
            print_error(f"  Failed to migrate {table_name}: {e}")
            self.migration_stats[table_name] = {'rows': 0, 'status': 'failed', 'error': str(e)}
            if not self.dry_run:
                self.target_session.rollback()
            return False
    
    def update_sequences(self):
        """Update PostgreSQL sequences after migration"""
        if self.target_url.startswith('sqlite'):
            return True  # SQLite doesn't use sequences
        
        print_header("Updating PostgreSQL Sequences")
        
        tables_with_ids = [
            'user', 'device', 'category', 'operating_system',
            'monitoring_config', 'device_health_check',
            'device_status_history', 'device_uptime_stats'
        ]
        
        for table_name in tables_with_ids:
            try:
                # Get max ID from table
                query = f"SELECT MAX(id) FROM {table_name}"
                result = self.target_session.execute(query).fetchone()
                max_id = result[0] if result[0] else 0
                
                # Update sequence
                if max_id > 0:
                    seq_name = f"{table_name}_id_seq"
                    update_query = f"SELECT setval('{seq_name}', {max_id})"
                    
                    if not self.dry_run:
                        self.target_session.execute(update_query)
                        self.target_session.commit()
                        print_success(f"Updated sequence {seq_name} to {max_id}")
                    else:
                        print_info(f"[DRY RUN] Would update {seq_name} to {max_id}")
                        
            except Exception as e:
                print_warning(f"Could not update sequence for {table_name}: {e}")
        
        return True
    
    def verify_migration(self):
        """Verify data was migrated correctly"""
        print_header("Verifying Migration")
        
        for table_name in self.get_table_order():
            source_meta = MetaData()
            source_meta.reflect(bind=self.source_engine)
            source_table = source_meta.tables[table_name]
            
            target_meta = MetaData()
            target_meta.reflect(bind=self.target_engine)
            target_table = target_meta.tables[table_name]
            
            source_count = len(self.source_session.execute(select(source_table)).fetchall())
            target_count = len(self.target_session.execute(select(target_table)).fetchall())
            
            if source_count == target_count:
                print_success(f"{table_name}: {source_count} rows ✓")
            else:
                print_error(f"{table_name}: Source={source_count}, Target={target_count} ✗")
    
    def print_summary(self):
        """Print migration summary"""
        print_header("Migration Summary")
        
        total_rows = sum(stats['rows'] for stats in self.migration_stats.values())
        success_count = sum(1 for stats in self.migration_stats.values() if stats['status'] in ['success', 'dry-run'])
        failed_count = sum(1 for stats in self.migration_stats.values() if stats['status'] == 'failed')
        
        print(f"\nTotal tables processed: {len(self.migration_stats)}")
        print(f"Total rows migrated: {total_rows}")
        print(f"Successful tables: {success_count}")
        print(f"Failed tables: {failed_count}")
        
        if self.dry_run:
            print_warning("\n*** DRY RUN MODE - No changes were committed ***")
        
        if failed_count > 0:
            print_error("\nFailed tables:")
            for table, stats in self.migration_stats.items():
                if stats['status'] == 'failed':
                    print(f"  - {table}: {stats.get('error', 'Unknown error')}")
    
    def run(self):
        """Execute the migration"""
        start_time = datetime.now()
        
        print_header("PostgreSQL Migration - v3.0.0")
        print(f"Started: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
        
        if self.dry_run:
            print_warning("Running in DRY RUN mode - no changes will be committed")
        
        # Connect to databases
        if not self.connect():
            return False
        
        # Verify target schema
        if not self.verify_schema():
            return False
        
        # Migrate each table
        print_header("Migrating Data")
        for table_name in self.get_table_order():
            if not self.migrate_table(table_name):
                print_error(f"Failed to migrate {table_name}")
                # Continue with other tables
        
        # Update sequences
        if not self.dry_run and self.target_url.startswith('postgresql'):
            self.update_sequences()
        
        # Verify migration
        if not self.dry_run:
            self.verify_migration()
        
        # Print summary
        self.print_summary()
        
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        print(f"\nCompleted in {duration:.2f} seconds")
        
        return True

def main():
    parser = argparse.ArgumentParser(description='Migrate data from SQLite to PostgreSQL')
    parser.add_argument('--source', help='Source database URL (default: from .env or sqlite:///data/homelab.db)')
    parser.add_argument('--target', help='Target database URL (default: from .env DATABASE_URL)')
    parser.add_argument('--dry-run', action='store_true', help='Test migration without committing')
    
    args = parser.parse_args()
    
    # Determine source database
    if args.source:
        source_url = args.source
    elif os.path.exists('data/homelab.db'):
        source_url = 'sqlite:///data/homelab.db'
    else:
        print_error("No source database specified and data/homelab.db not found")
        return 1
    
    # Determine target database
    if args.target:
        target_url = args.target
    else:
        # Try to load from environment
        from dotenv import load_dotenv
        load_dotenv()
        target_url = os.getenv('DATABASE_URL')
        if not target_url or target_url.startswith('sqlite'):
            print_error("No PostgreSQL target database specified in DATABASE_URL")
            print_info("Set DATABASE_URL environment variable or use --target argument")
            return 1
    
    # Validate databases are different
    if source_url == target_url:
        print_error("Source and target databases must be different")
        return 1
    
    # Run migration
    migrator = DatabaseMigrator(source_url, target_url, args.dry_run)
    success = migrator.run()
    
    return 0 if success else 1

if __name__ == '__main__':
    sys.exit(main())
