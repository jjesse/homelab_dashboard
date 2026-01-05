"""
Admin routes for user management.

This module handles administrative functions:
- User management interface
- Password resets
- Admin privilege management
- User deletion
"""

from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_required, current_user

from app import db
from app.models import User
from app.decorators import admin_required
from app.security import require_valid_referrer
from app.utils import generate_temporary_password


# Create blueprint
admin_bp = Blueprint('admin', __name__)


# ============================================================================
# Admin Routes
# ============================================================================

@admin_bp.route('/users')
@login_required
@admin_required
def user_management():
    """Admin page for managing users"""
    users = User.query.order_by(User.created_at.desc()).all()
    return render_template('admin/user_management.html', title='User Management', users=users)


@admin_bp.route('/users/<int:user_id>/reset-password', methods=['POST'])
@login_required
@admin_required
@require_valid_referrer
def reset_user_password(user_id):
    """Admin route to reset a user's password"""
    user = User.query.get_or_404(user_id)
    
    # Prevent admins from resetting their own password this way
    if user.id == current_user.id:
        flash('You cannot reset your own password through admin panel. Use the profile page instead.', 'warning')
        return redirect(url_for('admin.user_management'))
    
    # Generate a temporary password
    temp_password = generate_temporary_password()
    
    user.set_password(temp_password)
    db.session.commit()
    
    flash(f'Password reset for {user.username}. Temporary password: {temp_password}', 'success')
    return redirect(url_for('admin.user_management'))


@admin_bp.route('/users/<int:user_id>/toggle-admin', methods=['POST'])
@login_required
@admin_required
@require_valid_referrer
def toggle_admin_status(user_id):
    """Admin route to toggle admin status of a user"""
    user = User.query.get_or_404(user_id)
    
    # Prevent admins from removing their own admin status
    if user.id == current_user.id:
        flash('You cannot modify your own admin status.', 'warning')
        return redirect(url_for('admin.user_management'))
    
    if user.is_admin:
        if user.remove_admin():
            db.session.commit()
            flash(f'Removed admin privileges from {user.username}.', 'success')
        else:
            flash(f'Cannot remove admin privileges from {user.username}. At least one admin must remain.', 'warning')
    else:
        user.make_admin()
        db.session.commit()
        flash(f'Granted admin privileges to {user.username}.', 'success')
    
    return redirect(url_for('admin.user_management'))


@admin_bp.route('/users/<int:user_id>/delete', methods=['POST'])
@login_required
@admin_required
@require_valid_referrer
def delete_user(user_id):
    """Admin route to delete a user"""
    user = User.query.get_or_404(user_id)
    
    # Prevent admins from deleting themselves
    if user.id == current_user.id:
        flash('You cannot delete your own account.', 'warning')
        return redirect(url_for('admin.user_management'))
    
    # Prevent deletion of last admin
    if user.is_admin and User.get_admin_count() <= 1:
        flash(f'Cannot delete {user.username}. At least one admin must remain.', 'warning')
        return redirect(url_for('admin.user_management'))
    
    username = user.username
    db.session.delete(user)
    db.session.commit()
    
    flash(f'User {username} has been deleted.', 'success')
    return redirect(url_for('admin.user_management'))
