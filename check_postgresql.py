#!/usr/bin/env python3
"""
PostgreSQL Health Check Script
Version: 3.0.0
Purpose: Verify PostgreSQL connection, schema, and performance

Usage:
    python3 check_postgresql.py [--verify-data] [--benchmark]
"""

import argparse
import sys
import os
import time
from datetime import datetime
from sqlalchemy import create_engine, text, inspect
from sqlalchemy.exc import SQLAlchemyError
from dotenv import load_dotenv

# Load environment
load_dotenv()

# Color codes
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

class PostgreSQLHealthCheck:
    def __init__(self, database_url=None):
        self.database_url = database_url or os.getenv('DATABASE_URL')
        self.engine = None
        
    def check_connection(self):
        """Test database connection"""
        print_header("Database Connection")
        
        if not self.database_url:
            print_error("No DATABASE_URL configured")
            return False
        
        # Mask password in output
        display_url = self.database_url.split('@')[0].split('://')[0] + '://***@' + self.database_url.split('@')[-1]
        print_info(f"URL: {display_url}")
        
        try:
            self.engine = create_engine(self.database_url)
            with self.engine.connect() as conn:
                result = conn.execute(text("SELECT version()"))
                version = result.fetchone()[0]
                print_success("Connection successful")
                print_info(f"Version: {version.split(',')[0]}")
            return True
        except Exception as e:
            print_error(f"Connection failed: {e}")
            return False
    
    def check_schema(self):
        """Verify database schema"""
        print_header("Database Schema")
        
        inspector = inspect(self.engine)
        tables = inspector.get_table_names()
        
        required_tables = [
            'user', 'device', 'category', 'operating_system',
            'monitoring_config', 'device_health_check',
            'device_status_history', 'device_uptime_stats',
            'alembic_version'
        ]
        
        print_info(f"Total tables: {len(tables)}")
        
        all_present = True
        for table in required_tables:
            if table in tables:
                print_success(f"Table '{table}' exists")
            else:
                print_error(f"Table '{table}' missing")
                all_present = False
        
        if not all_present:
            print_warning("Run 'flask db upgrade' to create missing tables")
            return False
        
        return True
    
    def check_indexes(self):
        """Verify indexes exist"""
        print_header("Database Indexes")
        
        inspector = inspect(self.engine)
        
        critical_indexes = {
            'device': ['ix_device_user_id', 'ix_device_category_id', 'ix_device_status'],
            'category': ['ix_category_user_id'],
            'operating_system': ['ix_operating_system_user_id'],
        }
        
        all_present = True
        for table, indexes in critical_indexes.items():
            table_indexes = [idx['name'] for idx in inspector.get_indexes(table)]
            for idx_name in indexes:
                if idx_name in table_indexes:
                    print_success(f"{table}.{idx_name}")
                else:
                    print_warning(f"{table}.{idx_name} missing")
        
        return all_present
    
    def verify_data(self):
        """Verify data integrity"""
        print_header("Data Verification")
        
        checks = [
            ("Users", "SELECT COUNT(*) FROM \"user\""),
            ("Devices", "SELECT COUNT(*) FROM device"),
            ("Categories", "SELECT COUNT(*) FROM category"),
            ("Operating Systems", "SELECT COUNT(*) FROM operating_system"),
            ("Monitoring Configs", "SELECT COUNT(*) FROM monitoring_config"),
        ]
        
        with self.engine.connect() as conn:
            for name, query in checks:
                try:
                    result = conn.execute(text(query))
                    count = result.fetchone()[0]
                    print_info(f"{name}: {count}")
                except Exception as e:
                    print_error(f"{name}: Query failed - {e}")
    
    def benchmark_queries(self):
        """Benchmark query performance"""
        print_header("Performance Benchmarks")
        
        benchmarks = [
            ("Simple SELECT", "SELECT * FROM device LIMIT 10"),
            ("JOIN Query", "SELECT d.*, c.name FROM device d JOIN category c ON d.category_id = c.id LIMIT 10"),
            ("COUNT Query", "SELECT COUNT(*) FROM device"),
            ("Aggregation", "SELECT category_id, COUNT(*) FROM device GROUP BY category_id"),
        ]
        
        with self.engine.connect() as conn:
            for name, query in benchmarks:
                try:
                    start = time.time()
                    result = conn.execute(text(query))
                    result.fetchall()  # Ensure all data is fetched
                    duration = (time.time() - start) * 1000  # Convert to ms
                    
                    if duration < 10:
                        print_success(f"{name}: {duration:.2f}ms")
                    elif duration < 100:
                        print_info(f"{name}: {duration:.2f}ms")
                    else:
                        print_warning(f"{name}: {duration:.2f}ms")
                except Exception as e:
                    print_error(f"{name}: {e}")
    
    def check_connection_pool(self):
        """Check connection pool settings"""
        print_header("Connection Pool")
        
        print_info(f"Pool Size: {os.getenv('DB_POOL_SIZE', '10')}")
        print_info(f"Max Overflow: {os.getenv('DB_MAX_OVERFLOW', '20')}")
        print_info(f"Pool Timeout: {os.getenv('DB_POOL_TIMEOUT', '30')}s")
        print_info(f"Pool Recycle: {os.getenv('DB_POOL_RECYCLE', '3600')}s")
    
    def run(self, verify_data=False, benchmark=False):
        """Run all health checks"""
        print_header("PostgreSQL Health Check - v3.0.0")
        print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Connection check
        if not self.check_connection():
            return False
        
        # Schema check
        if not self.check_schema():
            return False
        
        # Index check
        self.check_indexes()
        
        # Optional checks
        if verify_data:
            self.verify_data()
        
        if benchmark:
            self.benchmark_queries()
        
        # Connection pool info
        self.check_connection_pool()
        
        print_header("Health Check Complete")
        print_success("PostgreSQL is ready for use!")
        
        return True

def main():
    parser = argparse.ArgumentParser(description='PostgreSQL Health Check')
    parser.add_argument('--verify-data', action='store_true', help='Verify data counts')
    parser.add_argument('--benchmark', action='store_true', help='Run performance benchmarks')
    parser.add_argument('--database-url', help='Override DATABASE_URL')
    
    args = parser.parse_args()
    
    checker = PostgreSQLHealthCheck(args.database_url)
    success = checker.run(args.verify_data, args.benchmark)
    
    return 0 if success else 1

if __name__ == '__main__':
    sys.exit(main())
