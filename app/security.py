"""
Security utilities for input sanitization and data validation
"""

import bleach
import re
from flask import request, abort
from functools import wraps
import ipaddress
from urllib.parse import urlparse

# Allowed HTML tags for rich text fields (if any)
ALLOWED_TAGS = [
    'p', 'br', 'strong', 'em', 'u', 'ol', 'ul', 'li',
    'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
    'blockquote', 'code', 'pre', 'img', 'div'
]

ALLOWED_ATTRIBUTES = {
    '*': ['class'],
    'a': ['href', 'title'],
    'abbr': ['title'],
    'acronym': ['title'],
    'img': ['src', 'alt', 'title']
}


def sanitize_html(text):
    """
    Sanitize HTML content to prevent XSS attacks
    """
    # Normalize falsy inputs to empty string for predictable output
    if not text:
        return ''

    # Ensure we operate on text
    text = str(text)

    # Remove script and style elements including their content
    text = re.sub(r'<script[^>]*>.*?</script>', '', text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r'<style[^>]*>.*?</style>', '', text, flags=re.IGNORECASE | re.DOTALL)

    try:
        return bleach.clean(
            text,
            tags=ALLOWED_TAGS,
            attributes=ALLOWED_ATTRIBUTES,
            strip=True
        )
    except TypeError:
        # In case bleach throws for unexpected input, fall back to a safe string
        return str(text)

def sanitize_text(text):
    """
    Sanitize plain text input by removing potentially dangerous characters
    """
    if not text:
        return text
    
    # Remove null bytes and control characters except newlines and tabs
    text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]', '', str(text))
    
    # Limit length to prevent buffer overflow attacks
    max_length = 10000  # Adjust based on field requirements
    if len(text) > max_length:
        text = text[:max_length]
    
    return text.strip()

def validate_hostname(hostname):
    """
    Validate hostname format and sanitize
    """
    if not hostname:
        return False, "Hostname is required"
    
    hostname = sanitize_text(hostname)
    
    # RFC 1123 hostname validation
    if len(hostname) > 253:
        return False, "Hostname too long (max 253 characters)"
    
    # Check for valid characters
    if not re.match(r'^[a-zA-Z0-9.-]+$', hostname):
        return False, "Hostname contains invalid characters"
    
    # Check for valid format
    if not re.match(r'^[a-zA-Z0-9]([a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(\.[a-zA-Z0-9]([a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)*$', hostname):
        return False, "Invalid hostname format"
    
    return True, hostname

def validate_ip_address(ip):
    """
    Validate IP address (IPv4 or IPv6)
    """
    if not ip:
        return False, "IP address is required"
    
    ip = sanitize_text(ip)
    
    try:
        ipaddress.ip_address(ip)
        return True, ip
    except ValueError:
        return False, "Invalid IP address format"

def validate_network_name(network_name):
    """
    Validate network name
    """
    if not network_name:
        return True, ""  # Network name is optional
    
    network_name = sanitize_text(network_name)
    
    if len(network_name) > 100:
        return False, "Network name too long (max 100 characters)"
    
    # Allow alphanumeric, spaces, hyphens, underscores, dots
    if not re.match(r'^[a-zA-Z0-9 ._-]+$', network_name):
        return False, "Network name contains invalid characters"
    
    return True, network_name

def validate_category_name(category_name):
    """
    Validate category name
    """
    if not category_name:
        return False, "Category name is required"
    
    category_name = sanitize_text(category_name)
    
    if len(category_name) > 50:
        return False, "Category name too long (max 50 characters)"
    
    # Allow alphanumeric, spaces, hyphens, underscores
    if not re.match(r'^[a-zA-Z0-9 _-]+$', category_name):
        return False, "Category name contains invalid characters"
    
    return True, category_name

def validate_hex_color(color):
    """
    Validate hex color code
    """
    if not color:
        return False, "Color is required"
    
    color = sanitize_text(color)
    
    # Ensure it starts with # and has valid hex format
    if not re.match(r'^#[0-9A-Fa-f]{6}$', color):
        return False, "Invalid hex color format (use #RRGGBB)"
    
    return True, color

def validate_notes(notes):
    """
    Validate and sanitize notes field
    """
    if not notes:
        return True, ""
    
    # Sanitize HTML content
    notes = sanitize_html(notes)
    
    if len(notes) > 5000:
        return False, "Notes too long (max 5000 characters)"
    
    return True, notes

def check_sql_injection_patterns(text):
    """
    Check for common SQL injection patterns
    """
    if not text:
        return True
    
    # Common SQL injection patterns
    # Common SQL injection patterns (keywords use word boundaries)
    dangerous_patterns = [
        r"('|\\'|;|--|\\[|]|\\[*]|%)",
        r"\b(union|select|insert|delete|update|drop|create|alter|exec|execute)\b"
    ]
    
    text_lower = str(text).lower()
    
    for pattern in dangerous_patterns:
        if re.search(pattern, text_lower, re.IGNORECASE):
            return False
    
    return True

def require_valid_referrer(f):
    """
    Decorator to check for valid referrer to prevent CSRF
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        referrer = request.headers.get('Referer')
        if referrer:
            parsed = urlparse(referrer)
            if parsed.netloc and parsed.netloc != request.host:
                abort(403)  # Forbidden
        return f(*args, **kwargs)
    return decorated_function

def sanitize_form_data(form_data):
    """
    Sanitize all form data
    """
    sanitized = {}
    
    for key, value in form_data.items():
        if isinstance(value, str):
            # Check for SQL injection patterns
            if not check_sql_injection_patterns(value):
                abort(400, description="Invalid input detected")
            
            # Sanitize the text
            sanitized[key] = sanitize_text(value)
        else:
            sanitized[key] = value
    
    return sanitized