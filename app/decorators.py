"""
Custom decorators for route protection and access control.

This module provides Flask route decorators for:
- Admin privilege enforcement
- Additional security checks
- Request validation
"""

from functools import wraps
from flask import flash, redirect, url_for
from flask_login import current_user


def admin_required(f):
    """
    Decorator to require admin privileges for a route.
    
    Usage:
        @app.route('/admin/users')
        @login_required
        @admin_required
        def admin_users():
            # Admin-only code here
            pass
    
    Note: This decorator should be placed AFTER @login_required
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('You need to log in to access this page.', 'warning')
            return redirect(url_for('auth.login'))
        if not current_user.is_admin:
            flash('Administrator privileges required.', 'error')
            return redirect(url_for('device.dashboard'))
        return f(*args, **kwargs)
    return decorated_function
