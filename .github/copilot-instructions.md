# Homelab Device Tracker - AI Coding Agent Instructions

## Project Architecture

This is a **Flask web application** for homelab device tracking with user authentication, real-time monitoring, and multi-deployment support (standalone, Docker, corporate networks). Current version: **v2.3.0**.

### Core Components
- **Flask app factory pattern**: `app/__init__.py` creates app with extensions (SQLAlchemy, Flask-Login, Flask-Migrate, Flask-SocketIO, Flask-Limiter, CSRF)
- **Blueprint architecture**: 6 blueprints registered - `main_bp`, `auth_bp`, `device_bp`, `admin_bp`, `api_bp`, `monitoring_bp` (see `app/routes.py`, `app/api.py`, `app/monitoring_routes.py`)
- **Database**: SQLite (dev) or PostgreSQL (prod) via SQLAlchemy ORM with Flask-Migrate for schema migrations
- **Entry point**: `run.py` initializes database and starts app on port 5001

### Key Models (`app/models.py`)
- **User**: Authentication with `is_admin` flag; first registered user auto-becomes admin
- **Device**: Core entity with user ownership, category FK, status tracking (`online`/`offline`/`unknown`), `last_seen` timestamps
- **Category**: Color-coded device categories; `is_default` flag for system categories vs user-created
- **Monitoring models**: `MonitoringConfig`, `DeviceHealthCheck`, `DeviceStatusHistory`, `DeviceUptimeStats` for background monitoring system

## Critical Development Workflows

### Database Migrations
```bash
# Create migration after model changes
flask db migrate -m "description"
flask db upgrade
```
Migrations live in `migrations/versions/` - always review auto-generated migrations before applying.

### Running the Application

**Development (recommended)**:
```bash
./run-dev.sh  # Auto-detects environment, uses docker-compose.dev.yml or simple_app.py
```

**Docker deployments**:
```bash
./start.sh              # Standard Docker deployment with auto-detection
./start-zscaler.sh      # Corporate proxy/Zscaler environments
docker-compose up -d    # Production with PostgreSQL
```

**Standalone fallback** (no dependencies):
```bash
python3 simple_app.py  # Port 5000, zero external dependencies
```

### Testing
```bash
pytest                           # Run all tests
pytest tests/unit/               # Unit tests only
pytest tests/integration/        # Integration tests only
pytest --cov=app --cov-report=html  # Coverage report
```
Test config: `pytest.ini` requires 80% coverage. Fixtures in `tests/conftest.py` provide clean database, test users, and request contexts.

## Project-Specific Patterns

### Security & Input Validation
- **ALL form inputs**: Sanitized via `app/security.py` validators (`validate_hostname`, `validate_ip_address`, `sanitize_html`, etc.)
- **CSRF protection**: Enabled globally via Flask-WTF; all forms must extend `FlaskForm` with `{{ form.hidden_tag() }}`
- **Rate limiting**: Applied via `@limiter.limit()` decorator (e.g., login: "10 per minute", API: "60 per minute")
- **XSS prevention**: HTML sanitization using `bleach` library with strict allowed tags/attributes
- **Admin protection**: Use `@admin_required` decorator (from `app/routes.py`) for admin-only routes

### Form Pattern (`app/forms.py`)
```python
class DeviceForm(FlaskForm):
    hostname = StringField('Hostname', validators=[DataRequired()])
    # Custom validators from app.security
    def validate_hostname(self, hostname):
        validate_hostname(hostname.data)
```
All forms include custom validators that raise `ValidationError` on failure.

### Database Session Management
**CRITICAL**: Background monitoring (`app/monitoring.py`) runs in threads - always use fresh database sessions:
```python
with self.app.app_context():
    try:
        # Perform DB operations
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        # Handle error
```

### Blueprint Route Structure
Routes follow strict URL prefix patterns:
- `/auth/*` - Authentication (login, register, logout)
- `/devices/*` - Device CRUD, dashboard, statistics
- `/admin/*` - User management (admin-only)
- `/api/*` - RESTful API endpoints
- `/monitoring/*` - Health check configuration and status

### Admin System
- **First user privilege**: `User.create_first_admin()` in registration ensures first user gets `is_admin=True`
- **Password recovery**: Admin-based (no email required) - generates 12-char temporary passwords via admin panel
- **Safety restrictions**: Cannot remove last admin; users can't modify their own admin status
- **Navigation**: Admin menu items conditionally rendered via `{% if current_user.is_admin %}`

### Default Categories
`create_default_categories()` (in `app/routes.py` and `tests/conftest.py`) seeds database with predefined categories (Server, Network, Storage, etc.) with color codes. Called on app startup and in test fixtures.

## Multi-Platform Deployment Considerations

### Corporate Network Support (Zscaler)
- **Dockerfile**: Accepts `PIP_TRUSTED_HOST` and `PIP_INDEX_URL` build args for proxy environments
- **docker-compose.zscaler.yml**: Sets `PYTHONHTTPSVERIFY=0`, `CURL_CA_BUNDLE=""`, `REQUESTS_CA_BUNDLE=""`
- **Detection**: `start.sh` auto-detects Zscaler via port 9443/9400 checks or process name

### Multi-Architecture
- Docker images support x64 and ARM (Raspberry Pi)
- Test on both platforms when modifying Dockerfile or dependencies

## Monitoring System (v2.2.0)

**Background service**: `DeviceMonitor` class (`app/monitoring.py`) runs in daemon thread, performs periodic health checks
- **Context management**: Must wrap all DB operations in `with self.app.app_context()`
- **Configuration**: Per-user via `MonitoringConfig` model, managed through `/monitoring/config` UI
- **Health checks**: Uses `ping3` library for device reachability; stores results in `DeviceHealthCheck` and `DeviceStatusHistory`

**Critical fix**: GitLab Issue #8 resolved - proper Flask application context and session management in background threads.

## Disabled Features

**Network discovery** (⏸️ temporarily disabled for stability):
- Routes redirect to dashboard with warning flash messages
- Code preserved in Git history for future re-enablement
- References in `app/network_discovery.py` should not be modified

## Common Integration Points

### Adding New Device Fields
1. Update `Device` model in `app/models.py`
2. Create migration: `flask db migrate -m "add field"`
3. Update `DeviceForm` in `app/forms.py` with validation
4. Modify templates: `app/templates/devices/add_edit.html`, `app/templates/devices/dashboard.html`
5. Add to export/import: Update CSV serialization in `app/routes.py` device export/import routes

### Adding API Endpoints
- Create in `app/api.py` with `@api_bp.route()` decorator
- Apply `@login_required` and `@limiter.limit()` for all endpoints
- Return JSON via `jsonify()` with proper HTTP status codes
- Document in `app/templates/devices/api_docs.html`

### New Background Services
Follow `app/monitoring.py` pattern:
- Use daemon threads with Flask app context
- Implement proper error handling and session rollback
- Add configuration model for user-specific settings
- Create dedicated blueprint for management UI

## File Locations Reference

- **Routes**: Modular structure in `app/routes/` package:
  - `app/routes/auth_routes.py` - Authentication (main_bp, auth_bp)
  - `app/routes/admin_routes.py` - User management (admin_bp)
  - `app/routes_legacy.py` - Device routes (device_bp) - to be further refactored
- **Utilities**: `app/utils.py` - Shared functions (create_default_categories, etc.)
- **Decorators**: `app/decorators.py` - Custom route decorators (admin_required)
- **Templates**: `app/templates/{base,index,auth,devices,admin,monitoring}/`
- **Static files**: `static/{css,js}/` (includes local jQuery 3.6.0)
- **Database**: `data/homelab.db` (development), PostgreSQL (production)
- **Uploads**: `uploads/` for CSV imports
- **Migrations**: `migrations/versions/` for database schema changes

## Common Pitfalls

1. **Forgetting CSRF tokens**: All POST forms need `{{ form.hidden_tag() }}`
2. **Background thread DB access**: Must use `with app.app_context()` wrapper
3. **Admin decorator order**: Place `@admin_required` AFTER `@login_required`
4. **Category deletion**: Check for devices using category before deletion
5. **Password recovery**: No email system - use admin-based temporary passwords
6. **Session timeout**: 30 minutes (`PERMANENT_SESSION_LIFETIME` in `app/__init__.py`)

## Version History

- **v2.3.0**: Bulk operations UI, professional table sorting with column headers
- **v2.2.0**: Monitoring system with background service, GitLab Issue #8 resolution
- **v2.1.0**: Admin user management system, password recovery
- **v2.0.0**: Full Flask application with authentication and multi-platform support
