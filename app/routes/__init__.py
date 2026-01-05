"""
Routes package for Homelab Device Tracker.

This package organizes routes into separate modules for better maintainability:
- auth_routes: Authentication and main landing pages
- admin_routes: Admin user management
- device_routes: Device management (coming soon)

For backward compatibility, all blueprints and key functions are re-exported here.
"""

# Import blueprints from refactored modules
from app.routes.auth_routes import main_bp, auth_bp
from app.routes.admin_routes import admin_bp

# Import remaining blueprints from legacy routes.py
# TODO: Migrate device_bp to device_routes.py
from app.routes_legacy import device_bp, create_default_categories, analyze_ip_ranges

# Re-export everything for backward compatibility
__all__ = [
    'main_bp',
    'auth_bp', 
    'device_bp',
    'admin_bp',
    'create_default_categories',
    'analyze_ip_ranges',
]
