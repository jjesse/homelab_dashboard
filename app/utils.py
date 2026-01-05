"""
Utility functions for the Homelab Device Tracker application.

This module contains shared helper functions used across the application.
"""

import secrets
import string
from app import db
from app.models import Category, OperatingSystem


def create_default_categories():
    """
    Create default categories if they don't exist.
    
    This function is idempotent - safe to call multiple times.
    Categories marked as is_default=True are system categories.
    """
    default_cats = [
        ('Server', '#007bff'),      # Blue
        ('Network', '#28a745'),     # Green
        ('Storage', '#fd7e14'),     # Orange
        ('Security', '#dc3545'),    # Red
        ('IoT', '#6f42c1'),         # Purple
        ('Workstation', '#20c997'), # Teal
        ('Other', '#6c757d')        # Gray
    ]
    
    for name, color in default_cats:
        if not Category.query.filter_by(name=name, is_default=True).first():
            category = Category(name=name, color=color, is_default=True)
            db.session.add(category)
    
    db.session.commit()


def generate_temporary_password(length=12):
    """
    Generate a secure temporary password.
    
    Args:
        length (int): Length of the password to generate (default: 12)
    
    Returns:
        str: A random password containing letters and digits
    """
    alphabet = string.ascii_letters + string.digits
    return ''.join(secrets.choice(alphabet) for _ in range(length))


def create_default_operating_systems():
    """
    Create default operating system options if they don't exist.
    
    This function is idempotent - safe to call multiple times.
    OSes marked as is_default=True are system-provided options.
    """
    default_os_list = [
        'Windows Server 2022',
        'Windows Server 2019',
        'Windows Server 2016',
        'Windows 11',
        'Windows 10',
        'Ubuntu 24.04 LTS',
        'Ubuntu 22.04 LTS',
        'Ubuntu 20.04 LTS',
        'Ubuntu 18.04 LTS',
        'CentOS 9',
        'CentOS 8',
        'RHEL 9',
        'RHEL 8',
        'Debian 13',
        'Debian 12',
        'Debian 11',
        'Rocky Linux 9',
        'Rocky Linux 8',
        'AlmaLinux 9',
        'AlmaLinux 8',
        'SUSE Linux Enterprise 15',
        'openSUSE Leap 15',
        'macOS Sonoma',
        'macOS Ventura',
        'macOS Monterey',
        'FreeBSD 14',
        'FreeBSD 13',
        'VMware ESXi 8.0',
        'VMware ESXi 7.0',
        'Proxmox VE 8',
        'Proxmox VE 7',
        'Other'
    ]
    
    for os_name in default_os_list:
        if not OperatingSystem.query.filter_by(name=os_name, is_default=True).first():
            os_entry = OperatingSystem(name=os_name, is_default=True)
            db.session.add(os_entry)
    
    db.session.commit()


def format_bytes(bytes_value):
    """
    Format bytes into human-readable string.
    
    Args:
        bytes_value (int): Number of bytes
    
    Returns:
        str: Formatted string (e.g., "1.5 GB")
    """
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if bytes_value < 1024.0:
            return f"{bytes_value:.2f} {unit}"
        bytes_value /= 1024.0
    return f"{bytes_value:.2f} PB"
