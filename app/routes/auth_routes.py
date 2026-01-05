"""
Main and authentication routes for Homelab Device Tracker.

This module handles:
- Homepage and landing pages
- User authentication (login, register, logout)
- First-user admin setup
"""

from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.urls import url_parse

from app import db, limiter
from app.models import User
from app.forms import LoginForm, RegistrationForm
from app.utils import create_default_categories

# Create blueprints
main_bp = Blueprint('main', __name__)
auth_bp = Blueprint('auth', __name__)


# ============================================================================
# Main Routes
# ============================================================================

@main_bp.route('/')
def index():
    """Home page - redirect to dashboard if logged in"""
    if current_user.is_authenticated:
        return redirect(url_for('device.dashboard'))
    return render_template('index.html')


@main_bp.route('/dashboard')
@login_required
def dashboard():
    """Redirect to device dashboard"""
    return redirect(url_for('device.dashboard'))


# ============================================================================
# Authentication Routes
# ============================================================================

@auth_bp.route('/login', methods=['GET', 'POST'])
@limiter.limit("10 per minute")  # Prevent brute force attacks
def login():
    """User login"""
    if current_user.is_authenticated:
        return redirect(url_for('device.dashboard'))
    
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and user.check_password(form.password.data):
            login_user(user)
            next_page = request.args.get('next')
            if not next_page or url_parse(next_page).netloc != '':
                next_page = url_for('device.dashboard')
            flash('Login successful!', 'success')
            return redirect(next_page)
        flash('Invalid username or password', 'danger')
    
    return render_template('auth/login.html', title='Sign In', form=form)


@auth_bp.route('/register', methods=['GET', 'POST'])
@limiter.limit("5 per hour")  # Prevent spam registrations
def register():
    """User registration"""
    if current_user.is_authenticated:
        return redirect(url_for('device.dashboard'))
    
    form = RegistrationForm()
    if form.validate_on_submit():
        # Check if this will be the first user (admin)
        is_first_user = User.query.count() == 0
        
        user = User(username=form.username.data, email=form.email.data)
        user.set_password(form.password.data)
        
        # Make first user an admin
        if is_first_user:
            user.is_admin = True
            flash('Registration successful! As the first user, you have been granted administrator privileges.', 'success')
        else:
            flash('Registration successful! You can now log in.', 'success')
        
        db.session.add(user)
        db.session.commit()
        
        # Create default categories for new user
        create_default_categories()
        
        return redirect(url_for('auth.login'))
    
    return render_template('auth/register.html', title='Register', form=form)


@auth_bp.route('/logout')
@login_required
def logout():
    """User logout"""
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('main.index'))
