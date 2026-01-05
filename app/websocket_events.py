"""
WebSocket event handlers for real-time device monitoring.

This module provides real-time communication between the monitoring
service and web clients using WebSocket connections.
"""

from flask import request, current_app
from flask_login import current_user
from flask_socketio import emit, join_room, leave_room, disconnect
from datetime import datetime

from app import socketio, db
from app.models import Device, DeviceHealthCheck, MonitoringConfig
from app.monitoring import MonitoringManager


# Store active user connections
user_sessions = {}


@socketio.on('connect')
def handle_connect():
    """Handle client connection"""
    if not current_user.is_authenticated:
        disconnect()
        return False
    
    user_id = current_user.id
    session_id = request.sid
    
    # Track user session
    if user_id not in user_sessions:
        user_sessions[user_id] = set()
    user_sessions[user_id].add(session_id)
    
    # Join user-specific room
    join_room(f'user_{user_id}')
    
    current_app.logger.info(f'User {current_user.username} connected to monitoring (session: {session_id})')
    
    # Send initial monitoring status
    emit('monitoring_status', get_monitoring_status())


@socketio.on('disconnect')
def handle_disconnect(auth):
    """Handle client disconnection"""
    if current_user.is_authenticated:
        user_id = current_user.id
        session_id = request.sid
        
        # Remove from tracking
        if user_id in user_sessions:
            user_sessions[user_id].discard(session_id)
            if not user_sessions[user_id]:
                del user_sessions[user_id]
        
        leave_room(f'user_{user_id}')
        current_app.logger.info(f'User {current_user.username} disconnected from monitoring')


@socketio.on('subscribe_device_updates')
def handle_subscribe_device_updates(data):
    """Subscribe to updates for specific devices"""
    if not current_user.is_authenticated:
        return
    
    device_ids = data.get('device_ids', [])
    
    # Verify user owns these devices
    user_device_ids = [d.id for d in current_user.devices]
    valid_device_ids = [did for did in device_ids if did in user_device_ids]
    
    # Join device-specific rooms
    for device_id in valid_device_ids:
        join_room(f'device_{device_id}')
    
    emit('subscription_confirmed', {'device_ids': valid_device_ids})


@socketio.on('request_device_check')
def handle_manual_device_check(data):
    """Handle manual device check request"""
    if not current_user.is_authenticated:
        return
    
    device_id = data.get('device_id')
    if not device_id:
        emit('error', {'message': 'Device ID required'})
        return
    
    # Verify ownership
    device = Device.query.get(device_id)
    if not device or device.user_id != current_user.id:
        emit('error', {'message': 'Device not found or access denied'})
        return
    
    # Emit checking status
    emit('device_checking', {'device_id': device_id, 'hostname': device.hostname})
    
    # Perform check
    result = MonitoringManager.manual_device_check(device_id)
    
    # Emit result
    emit('device_check_result', {
        'device_id': device_id,
        'hostname': device.hostname,
        'result': result
    })
    
    # Also emit to device room for other subscribers
    socketio.emit('device_status_update', {
        'device_id': device_id,
        'hostname': device.hostname,
        'status': result.get('status'),
        'response_time': result.get('response_time'),
        'timestamp': datetime.utcnow().isoformat()
    }, room=f'device_{device_id}')


@socketio.on('get_monitoring_stats')
def handle_get_monitoring_stats():
    """Get current monitoring statistics"""
    if not current_user.is_authenticated:
        return
    
    emit('monitoring_stats', get_monitoring_status())


@socketio.on('bulk_device_check')
def handle_bulk_device_check(data):
    """Handle bulk device check request"""
    if not current_user.is_authenticated:
        return
    
    device_ids = data.get('device_ids', [])
    
    # Verify ownership
    user_device_ids = [d.id for d in current_user.devices]
    valid_device_ids = [did for did in device_ids if did in user_device_ids]
    
    if not valid_device_ids:
        emit('error', {'message': 'No valid devices to check'})
        return
    
    # Emit checking status
    emit('bulk_check_started', {'device_count': len(valid_device_ids)})
    
    # Perform checks
    results = []
    for device_id in valid_device_ids:
        device = Device.query.get(device_id)
        result = MonitoringManager.manual_device_check(device_id)
        
        results.append({
            'device_id': device_id,
            'hostname': device.hostname,
            'result': result
        })
        
        # Emit individual device update
        emit('device_check_result', {
            'device_id': device_id,
            'hostname': device.hostname,
            'result': result
        })
    
    # Emit completion
    emit('bulk_check_completed', {
        'checked_devices': len(results),
        'results': results
    })


def get_monitoring_status():
    """Get current monitoring status for the user"""
    if not current_user.is_authenticated:
        return {}
    
    from app.monitoring import device_monitor
    
    # Get monitoring service stats
    stats = device_monitor.get_monitoring_stats()
    
    # Get user's monitoring config
    config = MonitoringConfig.query.filter_by(user_id=current_user.id).first()
    
    # Get user device stats
    user_devices = current_user.devices
    device_status_counts = {}
    for device in user_devices:
        status = device.status
        device_status_counts[status] = device_status_counts.get(status, 0) + 1
    
    # Get recent health checks
    user_device_ids = [d.id for d in user_devices]
    recent_checks_count = DeviceHealthCheck.query.filter(
        DeviceHealthCheck.device_id.in_(user_device_ids),
        DeviceHealthCheck.checked_at >= datetime.utcnow().replace(minute=0, second=0, microsecond=0)
    ).count() if user_device_ids else 0
    
    return {
        'service_running': stats['running'],
        'total_checks': stats['total_checks_performed'],
        'success_rate': stats['success_rate'],
        'user_devices': len(user_devices),
        'device_status_counts': device_status_counts,
        'recent_checks_count': recent_checks_count,
        'config': {
            'ping_interval': config.ping_interval if config else 60,
            'health_check_interval': config.health_check_interval if config else 300,
            'alert_enabled': config.alert_enabled if config else True
        } if config else None,
        'timestamp': datetime.utcnow().isoformat()
    }


def broadcast_device_status_update(device_id, status_data):
    """Broadcast device status update to subscribed clients"""
    socketio.emit('device_status_update', {
        'device_id': device_id,
        **status_data,
        'timestamp': datetime.utcnow().isoformat()
    }, room=f'device_{device_id}')


def broadcast_monitoring_stats():
    """Broadcast monitoring statistics to all connected users"""
    for user_id in user_sessions:
        socketio.emit('monitoring_stats_update', get_monitoring_status(), room=f'user_{user_id}')


def notify_device_status_change(device_id, old_status, new_status, details=None):
    """Notify clients about device status changes"""
    device = Device.query.get(device_id)
    if not device:
        return
    
    notification_data = {
        'device_id': device_id,
        'hostname': device.hostname,
        'ip_address': device.ip_address,
        'old_status': old_status,
        'new_status': new_status,
        'details': details,
        'timestamp': datetime.utcnow().isoformat()
    }
    
    # Notify device-specific subscribers
    socketio.emit('device_status_changed', notification_data, room=f'device_{device_id}')
    
    # Notify user
    socketio.emit('device_alert', notification_data, room=f'user_{device.user_id}')


def send_health_check_update(device_id, check_result):
    """Send health check result to subscribers"""
    device = Device.query.get(device_id)
    if not device:
        return
    
    update_data = {
        'device_id': device_id,
        'hostname': device.hostname,
        'check_type': check_result.get('check_type', 'ping'),
        'status': check_result.get('status'),
        'response_time': check_result.get('response_time'),
        'error': check_result.get('error'),
        'timestamp': datetime.utcnow().isoformat()
    }
    
    # Send to device subscribers
    socketio.emit('health_check_update', update_data, room=f'device_{device_id}')


# Error handlers
@socketio.on_error_default
def default_error_handler(e):
    """Handle WebSocket errors"""
    current_app.logger.error(f'WebSocket error: {e}')
    emit('error', {'message': 'An error occurred during communication'})