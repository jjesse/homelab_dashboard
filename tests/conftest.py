"""
Test configuration and shared fixtures.

Supports both SQLite (default, fast) and PostgreSQL (optional, for integration testing).
Set PYTEST_DATABASE_URL environment variable to use PostgreSQL:
    export PYTEST_DATABASE_URL=postgresql://user:pass@localhost:5432/test_db
    pytest
"""
import os
import tempfile
import pytest
from sqlalchemy import create_engine, text
from app import create_app, db
from app.models import User, Category, Device
from werkzeug.security import generate_password_hash


def get_test_database_url():
    """Get test database URL from environment or use SQLite default."""
    return os.environ.get('PYTEST_DATABASE_URL', None)


def is_postgresql_test():
    """Check if testing with PostgreSQL."""
    db_url = get_test_database_url()
    return db_url and db_url.startswith('postgresql')


@pytest.fixture(scope='session')
def app():
    """Create application for testing."""
    test_db_url = get_test_database_url()
    
    if test_db_url:
        # Use provided database URL (PostgreSQL or custom SQLite)
        print(f"\n🧪 Testing with: {test_db_url.split('@')[1] if '@' in test_db_url else 'SQLite'}")
        
        # For PostgreSQL, create test database if needed
        if test_db_url.startswith('postgresql'):
            # Extract database name from URL
            db_name = test_db_url.split('/')[-1]
            base_url = test_db_url.rsplit('/', 1)[0]
            
            # Connect to postgres database to create test database
            engine = create_engine(f"{base_url}/postgres")
            with engine.connect() as conn:
                conn.execute(text("COMMIT"))  # Close transaction
                try:
                    conn.execute(text(f"DROP DATABASE IF EXISTS {db_name}"))
                    conn.execute(text(f"CREATE DATABASE {db_name}"))
                    print(f"✅ Created PostgreSQL test database: {db_name}")
                except Exception as e:
                    print(f"⚠️  Database setup: {e}")
            engine.dispose()
        
        app = create_app({
            'TESTING': True,
            'WTF_CSRF_ENABLED': False,
            'SQLALCHEMY_DATABASE_URI': test_db_url,
            'SECRET_KEY': 'test-secret-key',
            'RATELIMIT_STORAGE_URL': 'memory://',
            'RATELIMIT_ENABLED': False,  # Disable rate limiting in tests
            'SQLALCHEMY_ECHO': False  # Set to True for SQL query debugging
        })
        
        with app.app_context():
            db.create_all()
            create_default_categories()
            yield app
            db.session.remove()
            db.drop_all()
        
        # Cleanup PostgreSQL test database
        if test_db_url.startswith('postgresql'):
            engine = create_engine(f"{base_url}/postgres")
            with engine.connect() as conn:
                conn.execute(text("COMMIT"))
                try:
                    conn.execute(text(f"DROP DATABASE IF EXISTS {db_name}"))
                    print(f"🗑️  Dropped PostgreSQL test database: {db_name}")
                except Exception as e:
                    print(f"⚠️  Database cleanup: {e}")
            engine.dispose()
    else:
        # Default: Use temporary SQLite database
        db_fd, db_path = tempfile.mkstemp()
        print(f"\n🧪 Testing with: SQLite (temporary)")
        
        app = create_app({
            'TESTING': True,
            'WTF_CSRF_ENABLED': False,
            'SQLALCHEMY_DATABASE_URI': f'sqlite:///{db_path}',
            'SECRET_KEY': 'test-secret-key',
            'RATELIMIT_STORAGE_URL': 'memory://',
            'RATELIMIT_ENABLED': False
        })
        
        with app.app_context():
            db.create_all()
            create_default_categories()
            yield app
            
        # Clean up SQLite
        os.close(db_fd)
        os.unlink(db_path)


@pytest.fixture
def client(app):
    """Create test client."""
    return app.test_client()


@pytest.fixture
def runner(app):
    """Create test CLI runner."""
    return app.test_cli_runner()


@pytest.fixture
def app_context(app):
    """Create application context."""
    with app.app_context():
        yield app


@pytest.fixture
def request_context(app):
    """Create request context."""
    with app.test_request_context():
        yield


@pytest.fixture
def clean_db(app_context):
    """Clean database for each test."""
    db.session.query(Device).delete()
    db.session.query(User).delete()
    # Don't delete categories as they are needed for tests
    db.session.commit()
    yield
    db.session.query(Device).delete()
    db.session.query(User).delete()
    db.session.commit()


@pytest.fixture
def test_user(clean_db):
    """Create a test user."""
    user = User(
        username='testuser',
        email='test@example.com',
        password_hash=generate_password_hash('testpassword')
    )
    db.session.add(user)
    db.session.commit()
    return user


@pytest.fixture
def admin_user(clean_db):
    """Create an admin test user."""
    user = User(
        username='admin',
        email='admin@example.com',
        password_hash=generate_password_hash('adminpassword')
    )
    db.session.add(user)
    db.session.commit()
    return user


@pytest.fixture
def test_category(clean_db):
    """Create a test category."""
    category = Category.query.filter_by(name='Server').first()
    if not category:
        category = Category(name='Server', color='#dc3545')
        db.session.add(category)
        db.session.commit()
    return category


@pytest.fixture
def test_device(clean_db, test_user, test_category):
    """Create a test device."""
    device = Device(
        hostname='test-server',
        ip_address='192.168.1.100',
        network_name='home-network',
        category_id=test_category.id,
        user_id=test_user.id,
        status='online'
    )
    db.session.add(device)
    db.session.commit()
    return device


@pytest.fixture
def logged_in_user(client, test_user):
    """Log in a test user."""
    client.post('/login', data={
        'username': test_user.username,
        'password': 'testpassword'
    })
    return test_user


@pytest.fixture
def logged_in_admin(client, admin_user):
    """Log in an admin user."""
    client.post('/login', data={
        'username': admin_user.username,
        'password': 'adminpassword'
    })
    return admin_user


# Import create_default_categories from utils instead of duplicating
from app.utils import create_default_categories