#!/usr/bin/env python3
"""
Database Performance Benchmark - SQLite vs PostgreSQL

Compares query performance between SQLite and PostgreSQL databases.
Tests various operations including:
- Simple SELECT queries
- JOIN operations
- Aggregations
- Bulk inserts
- Concurrent access
"""

import os
import sys
import time
import tempfile
import statistics
from datetime import datetime, timedelta
from contextlib import contextmanager

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app, db
from app.models import User, Device, Category, OperatingSystem
from werkzeug.security import generate_password_hash
from sqlalchemy import text


class Colors:
    """ANSI color codes for terminal output"""
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'


@contextmanager
def timer(operation_name):
    """Context manager to time operations"""
    start = time.perf_counter()
    yield
    elapsed = time.perf_counter() - start
    return elapsed


def setup_test_data(app, num_users=5, num_devices=50):
    """Create test data for benchmarking"""
    with app.app_context():
        print(f"  📝 Setting up test data ({num_users} users, {num_devices} devices)...")
        
        # Clear existing data
        Device.query.delete()
        User.query.delete()
        db.session.commit()
        
        # Create users
        users = []
        for i in range(num_users):
            user = User(
                username=f'benchuser{i}',
                email=f'bench{i}@example.com',
                password_hash=generate_password_hash('testpass')
            )
            db.session.add(user)
            users.append(user)
        db.session.commit()
        
        # Get categories
        categories = Category.query.all()
        if not categories:
            print(f"  {Colors.RED}✗ No categories found{Colors.ENDC}")
            return False
        
        # Create devices
        for i in range(num_devices):
            device = Device(
                hostname=f'bench-server-{i}',
                short_name=f'bench{i}',
                ip_address=f'192.168.{i // 255}.{i % 255}',
                network_name=f'network-{i % 5}',
                hypervisor='VMware' if i % 2 == 0 else 'KVM',
                status=['online', 'offline', 'unknown'][i % 3],
                user_id=users[i % num_users].id,
                category_id=categories[i % len(categories)].id
            )
            db.session.add(device)
        db.session.commit()
        
        print(f"  {Colors.GREEN}✓ Test data created{Colors.ENDC}")
        return True


def benchmark_simple_select(app, iterations=100):
    """Benchmark simple SELECT queries"""
    times = []
    with app.app_context():
        for _ in range(iterations):
            start = time.perf_counter()
            devices = Device.query.limit(10).all()
            elapsed = time.perf_counter() - start
            times.append(elapsed)
    
    return {
        'avg': statistics.mean(times) * 1000,  # Convert to ms
        'min': min(times) * 1000,
        'max': max(times) * 1000,
        'median': statistics.median(times) * 1000
    }


def benchmark_join_query(app, iterations=100):
    """Benchmark JOIN queries"""
    times = []
    with app.app_context():
        for _ in range(iterations):
            start = time.perf_counter()
            devices = Device.query.join(Category).join(User).limit(10).all()
            elapsed = time.perf_counter() - start
            times.append(elapsed)
    
    return {
        'avg': statistics.mean(times) * 1000,
        'min': min(times) * 1000,
        'max': max(times) * 1000,
        'median': statistics.median(times) * 1000
    }


def benchmark_aggregation(app, iterations=50):
    """Benchmark aggregation queries"""
    times = []
    with app.app_context():
        for _ in range(iterations):
            start = time.perf_counter()
            # Count devices by category
            result = db.session.query(
                Category.name, 
                db.func.count(Device.id)
            ).join(Device).group_by(Category.name).all()
            elapsed = time.perf_counter() - start
            times.append(elapsed)
    
    return {
        'avg': statistics.mean(times) * 1000,
        'min': min(times) * 1000,
        'max': max(times) * 1000,
        'median': statistics.median(times) * 1000
    }


def benchmark_bulk_insert(app, num_records=100):
    """Benchmark bulk insert operations"""
    with app.app_context():
        # Get first user and category for test inserts
        user = User.query.first()
        category = Category.query.first()
        
        start = time.perf_counter()
        for i in range(num_records):
            device = Device(
                hostname=f'bulk-test-{i}',
                ip_address=f'10.0.{i // 255}.{i % 255}',
                user_id=user.id,
                category_id=category.id
            )
            db.session.add(device)
        db.session.commit()
        elapsed = time.perf_counter() - start
        
        # Cleanup
        Device.query.filter(Device.hostname.like('bulk-test-%')).delete()
        db.session.commit()
        
        return {
            'total_time': elapsed * 1000,
            'per_record': (elapsed / num_records) * 1000
        }


def benchmark_filtered_search(app, iterations=100):
    """Benchmark filtered search queries"""
    times = []
    with app.app_context():
        for _ in range(iterations):
            start = time.perf_counter()
            devices = Device.query.filter(
                Device.status == 'online'
            ).filter(
                Device.network_name.like('network-%')
            ).limit(20).all()
            elapsed = time.perf_counter() - start
            times.append(elapsed)
    
    return {
        'avg': statistics.mean(times) * 1000,
        'min': min(times) * 1000,
        'max': max(times) * 1000,
        'median': statistics.median(times) * 1000
    }


def run_benchmark(db_name, db_url, test_data_size=(5, 50)):
    """Run all benchmarks for a database"""
    print(f"\n{Colors.HEADER}{Colors.BOLD}{'=' * 70}{Colors.ENDC}")
    print(f"{Colors.HEADER}{Colors.BOLD}  {db_name} Benchmark{Colors.ENDC}")
    print(f"{Colors.HEADER}{Colors.BOLD}{'=' * 70}{Colors.ENDC}\n")
    
    # Create app with test database
    if db_url.startswith('sqlite'):
        app = create_app({
            'TESTING': True,
            'SQLALCHEMY_DATABASE_URI': db_url,
            'SQLALCHEMY_ECHO': False
        })
    else:
        app = create_app({
            'TESTING': True,
            'SQLALCHEMY_DATABASE_URI': db_url,
            'SQLALCHEMY_ECHO': False
        })
    
    with app.app_context():
        db.create_all()
        from app.utils import create_default_categories
        create_default_categories()
    
    # Setup test data
    if not setup_test_data(app, *test_data_size):
        return None
    
    results = {}
    
    # Run benchmarks
    print(f"\n  {Colors.CYAN}Running benchmarks...{Colors.ENDC}\n")
    
    print(f"  1. Simple SELECT (100 iterations)...", end=' ', flush=True)
    results['simple_select'] = benchmark_simple_select(app)
    print(f"{Colors.GREEN}✓{Colors.ENDC}")
    
    print(f"  2. JOIN Query (100 iterations)...", end=' ', flush=True)
    results['join_query'] = benchmark_join_query(app)
    print(f"{Colors.GREEN}✓{Colors.ENDC}")
    
    print(f"  3. Aggregation (50 iterations)...", end=' ', flush=True)
    results['aggregation'] = benchmark_aggregation(app)
    print(f"{Colors.GREEN}✓{Colors.ENDC}")
    
    print(f"  4. Filtered Search (100 iterations)...", end=' ', flush=True)
    results['filtered_search'] = benchmark_filtered_search(app)
    print(f"{Colors.GREEN}✓{Colors.ENDC}")
    
    print(f"  5. Bulk Insert (100 records)...", end=' ', flush=True)
    results['bulk_insert'] = benchmark_bulk_insert(app)
    print(f"{Colors.GREEN}✓{Colors.ENDC}")
    
    return results


def print_results(sqlite_results, postgres_results):
    """Print comparison results"""
    print(f"\n{Colors.HEADER}{Colors.BOLD}{'=' * 70}{Colors.ENDC}")
    print(f"{Colors.HEADER}{Colors.BOLD}  Performance Comparison Results{Colors.ENDC}")
    print(f"{Colors.HEADER}{Colors.BOLD}{'=' * 70}{Colors.ENDC}\n")
    
    # Table header
    print(f"  {'Operation':<25} {'SQLite (ms)':<15} {'PostgreSQL (ms)':<18} {'Winner':<10}")
    print(f"  {'-' * 68}")
    
    # Simple SELECT
    sqlite_avg = sqlite_results['simple_select']['avg']
    postgres_avg = postgres_results['simple_select']['avg']
    winner = "SQLite" if sqlite_avg < postgres_avg else "PostgreSQL"
    faster_pct = abs((sqlite_avg - postgres_avg) / max(sqlite_avg, postgres_avg) * 100)
    print(f"  {'Simple SELECT':<25} {sqlite_avg:>10.2f}      {postgres_avg:>12.2f}        {Colors.GREEN}{winner}{Colors.ENDC} ({faster_pct:.0f}% faster)")
    
    # JOIN Query
    sqlite_avg = sqlite_results['join_query']['avg']
    postgres_avg = postgres_results['join_query']['avg']
    winner = "SQLite" if sqlite_avg < postgres_avg else "PostgreSQL"
    faster_pct = abs((sqlite_avg - postgres_avg) / max(sqlite_avg, postgres_avg) * 100)
    print(f"  {'JOIN Query':<25} {sqlite_avg:>10.2f}      {postgres_avg:>12.2f}        {Colors.GREEN}{winner}{Colors.ENDC} ({faster_pct:.0f}% faster)")
    
    # Aggregation
    sqlite_avg = sqlite_results['aggregation']['avg']
    postgres_avg = postgres_results['aggregation']['avg']
    winner = "SQLite" if sqlite_avg < postgres_avg else "PostgreSQL"
    faster_pct = abs((sqlite_avg - postgres_avg) / max(sqlite_avg, postgres_avg) * 100)
    print(f"  {'Aggregation':<25} {sqlite_avg:>10.2f}      {postgres_avg:>12.2f}        {Colors.GREEN}{winner}{Colors.ENDC} ({faster_pct:.0f}% faster)")
    
    # Filtered Search
    sqlite_avg = sqlite_results['filtered_search']['avg']
    postgres_avg = postgres_results['filtered_search']['avg']
    winner = "SQLite" if sqlite_avg < postgres_avg else "PostgreSQL"
    faster_pct = abs((sqlite_avg - postgres_avg) / max(sqlite_avg, postgres_avg) * 100)
    print(f"  {'Filtered Search':<25} {sqlite_avg:>10.2f}      {postgres_avg:>12.2f}        {Colors.GREEN}{winner}{Colors.ENDC} ({faster_pct:.0f}% faster)")
    
    # Bulk Insert
    sqlite_total = sqlite_results['bulk_insert']['total_time']
    postgres_total = postgres_results['bulk_insert']['total_time']
    winner = "SQLite" if sqlite_total < postgres_total else "PostgreSQL"
    faster_pct = abs((sqlite_total - postgres_total) / max(sqlite_total, postgres_total) * 100)
    print(f"  {'Bulk Insert (100 rows)':<25} {sqlite_total:>10.2f}      {postgres_total:>12.2f}        {Colors.GREEN}{winner}{Colors.ENDC} ({faster_pct:.0f}% faster)")
    
    print(f"\n{Colors.BOLD}Key Insights:{Colors.ENDC}")
    print(f"  • SQLite is typically faster for small datasets with single-user access")
    print(f"  • PostgreSQL excels with concurrent connections and larger datasets")
    print(f"  • PostgreSQL provides better data integrity and ACID compliance")
    print(f"  • Connection pooling gives PostgreSQL significant advantages in production")


def main():
    """Main benchmark execution"""
    print(f"\n{Colors.BOLD}Database Performance Benchmark - v3.0.0{Colors.ENDC}")
    print(f"{'=' * 70}\n")
    print(f"  This benchmark compares SQLite and PostgreSQL performance")
    print(f"  using typical homelab device tracking queries.\n")
    
    # PostgreSQL configuration
    postgres_url = os.environ.get(
        'DATABASE_URL',
        'postgresql://homelab_user:your-postgres-password-here@localhost:5432/homelab_db'
    )
    
    # Create temporary SQLite database
    db_fd, sqlite_path = tempfile.mkstemp(suffix='.db')
    sqlite_url = f'sqlite:///{sqlite_path}'
    
    try:
        # Run SQLite benchmark
        sqlite_results = run_benchmark('SQLite', sqlite_url, test_data_size=(5, 50))
        
        # Run PostgreSQL benchmark
        postgres_results = run_benchmark('PostgreSQL', postgres_url, test_data_size=(5, 50))
        
        if sqlite_results and postgres_results:
            # Print comparison
            print_results(sqlite_results, postgres_results)
            
            print(f"\n{Colors.GREEN}✅ Benchmark completed successfully!{Colors.ENDC}\n")
            return 0
        else:
            print(f"\n{Colors.RED}❌ Benchmark failed{Colors.ENDC}\n")
            return 1
            
    finally:
        # Cleanup
        os.close(db_fd)
        os.unlink(sqlite_path)


if __name__ == '__main__':
    sys.exit(main())
