"""
Monitoring routes for real-time device status tracking.

This module provides web interface endpoints for:
- Monitoring configuration management
- Manual device health checks
- Monitoring service status
- Health check history
"""

from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for
from flask_login import login_required, current_user
from datetime import datetime, timedelta

from app import db
from app.models import (
    Device, DeviceHealthCheck, DeviceStatusHistory, 
    MonitoringConfig, DeviceUptimeStats
)
from app.monitoring import device_monitor, MonitoringManager
from app.forms import MonitoringConfigForm

monitoring_bp = Blueprint('monitoring', __name__)


@monitoring_bp.route('/config')
@login_required
def monitoring_config():
    """Display monitoring configuration page"""
    try:
        # Add session rollback to handle any previous transaction issues
        db.session.rollback()
        
        config = MonitoringConfig.query.filter_by(user_id=current_user.id).first()
        
        if not config:
            config = MonitoringManager.create_default_config(current_user.id)
            flash('Default monitoring configuration created.', 'info')
        
        form = MonitoringConfigForm(obj=config)
        
        # Get monitoring statistics (this is safe - no DB access)
        stats = device_monitor.get_monitoring_stats()
        
        # Get recent health checks for user's devices with error handling
        try:
            user_device_ids = [d.id for d in current_user.devices]
            if user_device_ids:
                recent_checks = DeviceHealthCheck.query.filter(
                    DeviceHealthCheck.device_id.in_(user_device_ids)
                ).order_by(DeviceHealthCheck.checked_at.desc()).limit(20).all()
            else:
                recent_checks = []
        except Exception as e:
            # If health check query fails, continue with empty list
            recent_checks = []
            flash('Warning: Could not load recent health checks.', 'warning')
        
        return render_template('monitoring/config.html', 
                             form=form, 
                             config=config, 
                             stats=stats,
                             recent_checks=recent_checks)
                             
    except Exception as e:
        # Log the error and show a user-friendly message
        flash(f'Error loading monitoring configuration: {str(e)}', 'error')
        # Try to recover by redirecting to dashboard
        return redirect(url_for('device.dashboard'))


@monitoring_bp.route('/config/update', methods=['POST'])
@login_required
def update_monitoring_config():
    """Update monitoring configuration"""
    config = MonitoringConfig.query.filter_by(user_id=current_user.id).first()
    
    if not config:
        config = MonitoringManager.create_default_config(current_user.id)
    
    form = MonitoringConfigForm()
    
    if form.validate_on_submit():
        config.ping_interval = form.ping_interval.data
        config.health_check_interval = form.health_check_interval.data
        config.offline_threshold = form.offline_threshold.data
        config.alert_enabled = form.alert_enabled.data
        config.email_alerts = form.email_alerts.data
        config.ping_timeout = form.ping_timeout.data
        config.concurrent_checks = form.concurrent_checks.data
        config.updated_at = datetime.utcnow()
        
        db.session.commit()
        flash('Monitoring configuration updated successfully.', 'success')
    else:
        flash('Error updating configuration. Please check your input.', 'error')
    
    return redirect(url_for('monitoring.monitoring_config'))


@monitoring_bp.route('/device/<int:device_id>/check')
@login_required
def manual_device_check(device_id):
    """Perform manual health check on a device"""
    device = Device.query.get_or_404(device_id)
    
    # Verify ownership
    if device.user_id != current_user.id:
        flash('Access denied.', 'error')
        return redirect(url_for('main.dashboard'))
    
    # Perform manual check
    result = MonitoringManager.manual_device_check(device_id)
    
    if 'error' in result:
        flash(f'Check failed: {result["error"]}', 'error')
    else:
        status_msg = f'Device {result["device"]} is {result["status"]}'
        if result['response_time']:
            status_msg += f' (response: {result["response_time"]:.1f}ms)'
        
        flash(status_msg, 'success' if result['status'] == 'online' else 'warning')
    
    return redirect(request.referrer or url_for('main.dashboard'))


@monitoring_bp.route('/device/<int:device_id>/history')
@login_required
def device_history(device_id):
    """Display device status history"""
    device = Device.query.get_or_404(device_id)
    
    # Verify ownership
    if device.user_id != current_user.id:
        flash('Access denied.', 'error')
        return redirect(url_for('main.dashboard'))
    
    # Get status history
    status_history = DeviceStatusHistory.query.filter_by(
        device_id=device_id
    ).order_by(DeviceStatusHistory.changed_at.desc()).limit(100).all()
    
    # Get health check history
    health_checks = DeviceHealthCheck.query.filter_by(
        device_id=device_id
    ).order_by(DeviceHealthCheck.checked_at.desc()).limit(100).all()
    
    # Calculate uptime statistics
    uptime_7d = device.get_uptime_percentage(days=7)
    uptime_30d = device.get_uptime_percentage(days=30)
    avg_response = device.get_average_response_time(hours=24)
    
    return render_template('monitoring/device_history.html',
                         device=device,
                         status_history=status_history,
                         health_checks=health_checks,
                         uptime_7d=uptime_7d,
                         uptime_30d=uptime_30d,
                         avg_response=avg_response)


@monitoring_bp.route('/status')
@login_required
def monitoring_status():
    """Display monitoring service status"""
    stats = device_monitor.get_monitoring_stats()
    
    # Get user's monitoring config
    config = MonitoringConfig.query.filter_by(user_id=current_user.id).first()
    
    # Get recent activity for user's devices
    user_device_ids = [d.id for d in current_user.devices]
    
    recent_status_changes = DeviceStatusHistory.query.filter(
        DeviceStatusHistory.device_id.in_(user_device_ids)
    ).order_by(DeviceStatusHistory.changed_at.desc()).limit(10).all()
    
    recent_health_checks = DeviceHealthCheck.query.filter(
        DeviceHealthCheck.device_id.in_(user_device_ids)
    ).order_by(DeviceHealthCheck.checked_at.desc()).limit(20).all()
    
    return render_template('monitoring/status.html',
                         stats=stats,
                         config=config,
                         recent_status_changes=recent_status_changes,
                         recent_health_checks=recent_health_checks)


@monitoring_bp.route('/api/stats')
@login_required
def api_monitoring_stats():
    """API endpoint for monitoring statistics"""
    stats = device_monitor.get_monitoring_stats()
    
    # Add user-specific stats
    user_device_ids = [d.id for d in current_user.devices]
    
    if user_device_ids:
        # Count devices by status
        device_status_counts = {}
        for device in current_user.devices:
            status = device.status
            device_status_counts[status] = device_status_counts.get(status, 0) + 1
        
        # Recent checks count
        recent_checks_count = DeviceHealthCheck.query.filter(
            DeviceHealthCheck.device_id.in_(user_device_ids),
            DeviceHealthCheck.checked_at >= datetime.utcnow() - timedelta(hours=1)
        ).count()
        
        stats.update({
            'user_devices': len(user_device_ids),
            'device_status_counts': device_status_counts,
            'recent_checks_count': recent_checks_count
        })
    
    return jsonify(stats)


@monitoring_bp.route('/api/device/<int:device_id>/status')
@login_required
def api_device_status(device_id):
    """API endpoint for individual device status"""
    device = Device.query.get_or_404(device_id)
    
    # Verify ownership
    if device.user_id != current_user.id:
        return jsonify({'error': 'Access denied'}), 403
    
    # Get latest health check
    latest_check = device.get_latest_health_check()
    
    return jsonify({
        'device_id': device.id,
        'hostname': device.hostname,
        'ip_address': device.ip_address,
        'status': device.status,
        'last_seen': device.last_seen.isoformat() if device.last_seen else None,
        'uptime_7d': device.get_uptime_percentage(days=7),
        'avg_response': device.get_average_response_time(hours=24),
        'latest_check': {
            'type': latest_check.check_type if latest_check else None,
            'status': latest_check.status if latest_check else None,
            'response_time': latest_check.response_time if latest_check else None,
            'checked_at': latest_check.checked_at.isoformat() if latest_check else None
        } if latest_check else None
    })


@monitoring_bp.route('/api/devices/bulk-check', methods=['POST'])
@login_required
def api_bulk_device_check():
    """API endpoint for bulk device health checks"""
    device_ids = request.json.get('device_ids', [])
    
    if not device_ids:
        return jsonify({'error': 'No device IDs provided'}), 400
    
    # Verify all devices belong to current user
    devices = Device.query.filter(
        Device.id.in_(device_ids),
        Device.user_id == current_user.id
    ).all()
    
    if len(devices) != len(device_ids):
        return jsonify({'error': 'Some devices not found or access denied'}), 403
    
    results = []
    for device in devices:
        result = MonitoringManager.manual_device_check(device.id)
        results.append({
            'device_id': device.id,
            'hostname': device.hostname,
            'result': result
        })
    
    return jsonify({
        'checked_devices': len(results),
        'results': results
    })


# Error handlers
@monitoring_bp.errorhandler(404)
def not_found_error(error):
    return render_template('errors/404.html'), 404


@monitoring_bp.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('errors/500.html'), 500