from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_wtf.csrf import CSRFProtect
from flask_socketio import SocketIO
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()

# Initialize extensions
db = SQLAlchemy()
login_manager = LoginManager()
migrate = Migrate()
csrf = CSRFProtect()
socketio = SocketIO(cors_allowed_origins="*")
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["1000 per day", "100 per hour"],
    storage_uri="memory://"
)

def create_app(test_config=None):
    # Get the parent directory of the app package (root directory)
    import os
    basedir = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
    
    app = Flask(__name__, 
                static_folder=os.path.join(basedir, 'static'),
                template_folder=os.path.join(basedir, 'app', 'templates'))
    
    # Configuration
    if test_config is None:
        # Normal configuration
        app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key-change-this')
        
        # Database configuration with PostgreSQL as default
        database_url = os.getenv('DATABASE_URL', 'postgresql://homelab_user:homelab_password@db:5432/homelab_db')
        app.config['SQLALCHEMY_DATABASE_URI'] = database_url
        app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
        app.config['WTF_CSRF_ENABLED'] = True
        
        # Database-specific connection pooling configuration
        if database_url.startswith('postgresql'):
            # PostgreSQL connection pooling
            app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
                'pool_size': int(os.getenv('DB_POOL_SIZE', 10)),
                'max_overflow': int(os.getenv('DB_MAX_OVERFLOW', 20)),
                'pool_timeout': int(os.getenv('DB_POOL_TIMEOUT', 30)),
                'pool_recycle': int(os.getenv('DB_POOL_RECYCLE', 3600)),
                'pool_pre_ping': True,
            }
        elif database_url.startswith('sqlite'):
            # SQLite connection configuration (fallback)
            app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
                'pool_pre_ping': True,
                'pool_recycle': 300,
                'connect_args': {
                    'check_same_thread': False,
                    'timeout': 30
                }
            }
        
        # Security configurations
        app.config['WTF_CSRF_TIME_LIMIT'] = 3600  # 1 hour CSRF token timeout
        app.config['PERMANENT_SESSION_LIFETIME'] = 1800  # 30 minutes session timeout
    else:
        # Test configuration
        app.config.update(test_config)
    
    # Initialize extensions with app
    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)
    socketio.init_app(app)
    limiter.init_app(app)
    
    # Configure SQLite for better concurrent access (only when using SQLite)
    database_url = app.config['SQLALCHEMY_DATABASE_URI']
    # Configure SQLite-specific settings (only for SQLite databases)
    if database_url.startswith('sqlite'):
        from sqlalchemy import event
        
        def set_sqlite_pragma(dbapi_conn, connection_record):
            # Check if this is actually a SQLite connection
            if hasattr(dbapi_conn, 'execute'):
                try:
                    cursor = dbapi_conn.cursor()
                    cursor.execute("PRAGMA journal_mode=WAL")  # Enable Write-Ahead Logging
                    cursor.execute("PRAGMA busy_timeout=30000")  # 30 second timeout
                    cursor.execute("PRAGMA synchronous=NORMAL")  # Faster writes
                    cursor.close()
                except Exception:
                    # Not a SQLite connection, skip PRAGMA commands
                    pass
        
        # Register listener with app context
        with app.app_context():
            event.listens_for(db.engine, "connect")(set_sqlite_pragma)
    
    # Login manager settings
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'info'
    
    # Import models to ensure they're registered with SQLAlchemy
    from app.models import (
        User, Device, Category, MonitoringConfig, 
        DeviceHealthCheck, DeviceStatusHistory, DeviceUptimeStats
    )
    from app.security_middleware import add_security_headers, check_session_security
    
    # Initialize monitoring system
    from app.monitoring import device_monitor
    device_monitor.init_app(app)
    
    # Auto-start monitoring in production (not in testing)
    if not app.config.get('TESTING', False) and os.getenv('FLASK_ENV') != 'testing':
        device_monitor.start_monitoring()
    
    # Register security middleware
    @app.after_request
    def after_request(response):
        return add_security_headers(response)
    
    @app.before_request
    def before_request():
        check_session_security()
    
    # Register blueprints
    from app.routes import main_bp, auth_bp, device_bp, admin_bp
    from app.api import api_bp
    from app.monitoring_routes import monitoring_bp
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(device_bp, url_prefix='/devices')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(api_bp, url_prefix='/api')
    app.register_blueprint(monitoring_bp, url_prefix='/monitoring')
    
    # Import WebSocket event handlers
    from app import websocket_events
    
    # User loader for Flask-Login
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
    
    return app