"""
Security middleware and helpers for Flask application
"""

from flask import request, g, session
from datetime import datetime, timedelta
import secrets

def add_security_headers(response):
    """Add security headers to all responses"""
    # Content Security Policy
    response.headers['Content-Security-Policy'] = (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://cdnjs.cloudflare.com https://cdn.socket.io; "
        "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://cdnjs.cloudflare.com; "
        "font-src 'self' https://cdnjs.cloudflare.com; "
        "img-src 'self' data:; "
        "connect-src 'self' wss: ws: https://cdn.jsdelivr.net https://cdnjs.cloudflare.com https://cdn.socket.io"
    )
    
    # Prevent clickjacking
    response.headers['X-Frame-Options'] = 'DENY'
    
    # Prevent MIME type sniffing
    response.headers['X-Content-Type-Options'] = 'nosniff'
    
    # Enable XSS protection
    response.headers['X-XSS-Protection'] = '1; mode=block'
    
    # Strict Transport Security (for HTTPS)
    if request.scheme == 'https':
        response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
    
    # Referrer Policy
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
    
    # Permissions Policy
    response.headers['Permissions-Policy'] = 'geolocation=(), microphone=(), camera=()'
    
    return response

def check_session_security():
    """Check session security and enforce timeouts"""
    if 'user_id' in session:
        # Check session timeout
        last_activity = session.get('last_activity')
        if last_activity:
            last_activity = datetime.fromisoformat(last_activity)
            if datetime.now() - last_activity > timedelta(minutes=30):
                session.clear()
                return False
        
        # Update last activity
        session['last_activity'] = datetime.now().isoformat()
        
        # Regenerate session ID periodically for security
        if not session.get('last_regeneration'):
            session['last_regeneration'] = datetime.now().isoformat()
        else:
            last_regen = datetime.fromisoformat(session['last_regeneration'])
            if datetime.now() - last_regen > timedelta(hours=1):
                # In a real app, you'd regenerate the session ID here
                session['last_regeneration'] = datetime.now().isoformat()
    
    return True

def generate_csrf_token():
    """Generate a CSRF token for forms"""
    if 'csrf_token' not in session:
        session['csrf_token'] = secrets.token_hex(16)
    return session['csrf_token']

def validate_csrf_token(token):
    """Validate CSRF token"""
    return token and session.get('csrf_token') == token

def log_security_event(event_type, details=None):
    """Log security events for monitoring"""
    timestamp = datetime.now().isoformat()
    ip_address = request.remote_addr
    user_agent = request.headers.get('User-Agent', 'Unknown')
    
    log_entry = {
        'timestamp': timestamp,
        'event_type': event_type,
        'ip_address': ip_address,
        'user_agent': user_agent,
        'details': details or {}
    }
    
    # In production, you might want to log to a file or external service
    print(f"Security Event: {event_type} from {ip_address} at {timestamp}")
    
    return log_entry