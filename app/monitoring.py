"""
Real-time device monitoring system for homelab tracker.

This module provides automated health checking, status monitoring,
and uptime tracking for devices in the homelab.

Database Support:
- Works with both SQLite and PostgreSQL
- Proper session management with Flask app context
- Automatic rollback on errors
- No database-specific workarounds needed
- GitLab Issue #8: Fixed database locking issues (v2.2.0)
"""

import time
import asyncio
import logging
import threading
import subprocess
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Dict, Optional, Tuple

import ping3
from flask import current_app
from sqlalchemy import and_

from app import db
from app.models import (
    Device, DeviceHealthCheck, DeviceStatusHistory, 
    MonitoringConfig, DeviceUptimeStats
)


class DeviceMonitor:
    """Main device monitoring service"""
    
    def __init__(self, app=None):
        self.app = app
        self.running = False
        self.monitor_thread = None
        self.logger = logging.getLogger(__name__)
        
        # Performance tracking
        self.last_check_duration = 0
        self.total_checks_performed = 0
        self.failed_checks = 0
        
    def init_app(self, app):
        """Initialize monitoring with Flask app"""
        self.app = app
        with app.app_context():
            self.logger.info("Device monitor initialized")
    
    def start_monitoring(self):
        """Start the monitoring service in a background thread"""
        if self.running:
            self.logger.warning("Monitoring already running")
            return
            
        self.running = True
        self.monitor_thread = threading.Thread(
            target=self._monitor_loop,
            daemon=True,
            name="DeviceMonitor"
        )
        self.monitor_thread.start()
        self.logger.info("Device monitoring service started")
    
    def stop_monitoring(self):
        """Stop the monitoring service"""
        self.running = False
        if self.monitor_thread and self.monitor_thread.is_alive():
            self.monitor_thread.join(timeout=5)
        self.logger.info("Device monitoring service stopped")
    
    def _monitor_loop(self):
        """Main monitoring loop"""
        while self.running:
            try:
                with self.app.app_context():
                    start_time = time.time()
                    
                    # Get all active monitoring configurations with fresh session
                    try:
                        configs = MonitoringConfig.query.all()
                    except Exception as e:
                        self.logger.error(f"Database error getting configs: {e}")
                        db.session.rollback()
                        time.sleep(30)
                        continue
                    
                    for config in configs:
                        if not self.running:
                            break
                        try:
                            self._process_user_devices(config)
                        except Exception as e:
                            self.logger.error(f"Error processing user {config.user_id}: {e}")
                            db.session.rollback()
                    
                    # Calculate performance metrics
                    self.last_check_duration = time.time() - start_time
                    
                    # Sleep for the minimum interval (default: 30 seconds)
                    sleep_time = self._get_sleep_interval(configs)
                    time.sleep(sleep_time)
                    
            except Exception as e:
                self.logger.error(f"Error in monitoring loop: {e}")
                # Make sure to rollback any corrupted session
                try:
                    db.session.rollback()
                except:
                    pass
                time.sleep(30)  # Wait before retrying
    
    def _process_user_devices(self, config: MonitoringConfig):
        """Process all devices for a specific user configuration"""
        try:
            # Get user's devices
            devices = Device.query.filter_by(user_id=config.user_id).all()
            
            if not devices:
                return
            
            # Check if it's time for ping checks
            if self._should_run_ping_checks(config):
                self._run_ping_checks(devices, config)
            
            # Check if it's time for detailed health checks
            if self._should_run_health_checks(config):
                self._run_health_checks(devices, config)
                
        except Exception as e:
            self.logger.error(f"Error processing devices for user {config.user_id}: {e}")
    
    def _should_run_ping_checks(self, config: MonitoringConfig) -> bool:
        """Determine if ping checks should run for this configuration"""
        # Simple time-based check (could be enhanced with last-run tracking)
        current_minute = datetime.utcnow().minute
        interval_minutes = config.ping_interval // 60
        
        if interval_minutes <= 0:
            return True  # Run every cycle for very frequent checks
        
        return current_minute % max(1, interval_minutes) == 0
    
    def _should_run_health_checks(self, config: MonitoringConfig) -> bool:
        """Determine if detailed health checks should run"""
        current_minute = datetime.utcnow().minute
        interval_minutes = config.health_check_interval // 60
        
        if interval_minutes <= 0:
            return False  # Don't run very frequent health checks
        
        return current_minute % max(5, interval_minutes) == 0
    
    def _run_ping_checks(self, devices: List[Device], config: MonitoringConfig):
        """Run ping checks on devices using concurrent execution"""
        self.logger.debug(f"Running ping checks for {len(devices)} devices")
        
        with ThreadPoolExecutor(max_workers=config.concurrent_checks) as executor:
            # Submit ping tasks
            future_to_device = {
                executor.submit(self._ping_device, device, config): device
                for device in devices
            }
            
            # Process results
            for future in as_completed(future_to_device):
                device = future_to_device[future]
                try:
                    result = future.result()
                    self._process_ping_result(device, result, config)
                    self.total_checks_performed += 1
                except Exception as e:
                    self.logger.error(f"Ping check failed for {device.hostname}: {e}")
                    self.failed_checks += 1
    
    def _ping_device(self, device: Device, config: MonitoringConfig) -> Dict:
        """Ping a single device and return results"""
        try:
            start_time = time.time()
            
            # Try ping3 first (requires privileges)
            try:
                response_time = ping3.ping(
                    device.ip_address, 
                    timeout=config.ping_timeout,
                    unit='ms'
                )
                
                duration = time.time() - start_time
                
                if response_time is not None:
                    return {
                        'status': 'success',
                        'response_time': response_time,
                        'error': None,
                        'duration': duration
                    }
                else:
                    return {
                        'status': 'timeout',
                        'response_time': None,
                        'error': 'Ping timeout',
                        'duration': duration
                    }
                    
            except PermissionError:
                # Fall back to system ping command
                result = subprocess.run(
                    ['ping', '-c', '1', '-W', str(config.ping_timeout), device.ip_address],
                    capture_output=True,
                    text=True,
                    timeout=config.ping_timeout + 2
                )
                
                duration = time.time() - start_time
                
                if result.returncode == 0:
                    # Parse ping output for response time
                    output = result.stdout
                    import re
                    time_match = re.search(r'time=(\d+\.?\d*)', output)
                    response_time = float(time_match.group(1)) if time_match else None
                    
                    return {
                        'status': 'success',
                        'response_time': response_time,
                        'error': None,
                        'duration': duration
                    }
                else:
                    return {
                        'status': 'timeout',
                        'response_time': None,
                        'error': 'Host unreachable',
                        'duration': duration
                    }
                
        except subprocess.TimeoutExpired:
            return {
                'status': 'timeout',
                'response_time': None,
                'error': 'Ping timeout',
                'duration': time.time() - start_time
            }
        except Exception as e:
            return {
                'status': 'error',
                'response_time': None,
                'error': str(e),
                'duration': time.time() - start_time
            }
    
    def _process_ping_result(self, device: Device, result: Dict, config: MonitoringConfig):
        """Process ping result and update device status"""
        try:
            # Record health check
            health_check = DeviceHealthCheck(
                device_id=device.id,
                check_type='ping',
                check_target=device.ip_address,
                status=result['status'],
                response_time=result['response_time'],
                error_message=result['error']
            )
            db.session.add(health_check)
            
            # Determine new device status
            new_status = self._calculate_device_status(device, result, config)
            old_status = device.status
            
            # Update device status if changed
            status_change = device.update_status(
                new_status, 
                trigger_type='health_check',
                trigger_details=f"Ping result: {result['status']}"
            )
            
            if status_change:
                self.logger.info(
                    f"Status changed for {device.hostname}: "
                    f"{status_change.previous_status} -> {new_status}"
                )
                
                # Send WebSocket notification for status change
                try:
                    from app.websocket_events import notify_device_status_change
                    notify_device_status_change(
                        device.id, 
                        old_status, 
                        new_status,
                        details=f"Ping result: {result['status']}"
                    )
                except ImportError:
                    pass  # WebSocket not available
            
            # Send health check update via WebSocket
            try:
                from app.websocket_events import send_health_check_update
                send_health_check_update(device.id, {
                    'check_type': 'ping',
                    'status': result['status'],
                    'response_time': result['response_time'],
                    'error': result['error']
                })
            except ImportError:
                pass  # WebSocket not available
            
            db.session.commit()
            
        except Exception as e:
            self.logger.error(f"Error processing ping result for {device.hostname}: {e}")
            db.session.rollback()
    
    def _calculate_device_status(self, device: Device, result: Dict, config: MonitoringConfig) -> str:
        """Calculate new device status based on ping result and history"""
        if result['status'] == 'success':
            return 'online'
        
        # Check failure threshold
        recent_checks = DeviceHealthCheck.query.filter(
            and_(
                DeviceHealthCheck.device_id == device.id,
                DeviceHealthCheck.check_type == 'ping',
                DeviceHealthCheck.checked_at >= datetime.utcnow() - timedelta(minutes=10)
            )
        ).order_by(DeviceHealthCheck.checked_at.desc()).limit(config.offline_threshold).all()
        
        # If we have enough recent checks and all failed, mark as offline
        if (len(recent_checks) >= config.offline_threshold and 
            all(check.status != 'success' for check in recent_checks)):
            return 'offline'
        
        # Otherwise, keep current status or mark as unknown
        return device.status if device.status in ['online', 'offline'] else 'unknown'
    
    def _run_health_checks(self, devices: List[Device], config: MonitoringConfig):
        """Run detailed health checks (could include port scans, HTTP checks, etc.)"""
        self.logger.debug(f"Running detailed health checks for {len(devices)} devices")
        
        # For now, just run enhanced ping checks with port scanning
        # This could be expanded to include HTTP checks, SSH checks, etc.
        
        with ThreadPoolExecutor(max_workers=min(5, config.concurrent_checks)) as executor:
            future_to_device = {
                executor.submit(self._detailed_health_check, device, config): device
                for device in devices[:10]  # Limit to prevent overload
            }
            
            for future in as_completed(future_to_device):
                device = future_to_device[future]
                try:
                    result = future.result()
                    self._process_health_check_result(device, result)
                except Exception as e:
                    self.logger.error(f"Health check failed for {device.hostname}: {e}")
    
    def _detailed_health_check(self, device: Device, config: MonitoringConfig) -> Dict:
        """Perform detailed health check on a device"""
        results = {
            'ping': self._ping_device(device, config),
            'checks_performed': ['ping']
        }
        
        # Could add more checks here:
        # - Port scanning for specific services
        # - HTTP health endpoint checks
        # - SSH connectivity tests
        # - SNMP queries for network devices
        
        return results
    
    def _process_health_check_result(self, device: Device, results: Dict):
        """Process detailed health check results"""
        try:
            for check_type, result in results.items():
                if check_type == 'checks_performed':
                    continue
                    
                health_check = DeviceHealthCheck(
                    device_id=device.id,
                    check_type=check_type,
                    check_target=device.ip_address,
                    status=result['status'],
                    response_time=result.get('response_time'),
                    error_message=result.get('error')
                )
                db.session.add(health_check)
            
            db.session.commit()
            
        except Exception as e:
            self.logger.error(f"Error processing health check for {device.hostname}: {e}")
            db.session.rollback()
    
    def _get_sleep_interval(self, configs: List[MonitoringConfig]) -> int:
        """Calculate optimal sleep interval based on configurations"""
        if not configs:
            return 60  # Default 1 minute
        
        min_interval = min(config.ping_interval for config in configs)
        return max(30, min_interval // 2)  # At least 30 seconds, but responsive
    
    def get_monitoring_stats(self) -> Dict:
        """Get monitoring service statistics"""
        return {
            'running': self.running,
            'last_check_duration': self.last_check_duration,
            'total_checks_performed': self.total_checks_performed,
            'failed_checks': self.failed_checks,
            'success_rate': (
                (self.total_checks_performed - self.failed_checks) / 
                max(1, self.total_checks_performed) * 100
            )
        }


class MonitoringManager:
    """Utility class for managing monitoring configurations and manual checks"""
    
    @staticmethod
    def create_default_config(user_id: int) -> MonitoringConfig:
        """Create default monitoring configuration for a user"""
        config = MonitoringConfig(
            user_id=user_id,
            ping_interval=60,  # 1 minute
            health_check_interval=300,  # 5 minutes
            offline_threshold=3,
            alert_enabled=True,
            email_alerts=False,
            ping_timeout=5,
            concurrent_checks=10
        )
        
        db.session.add(config)
        db.session.commit()
        return config
    
    @staticmethod
    def get_or_create_config(user_id: int) -> MonitoringConfig:
        """Get existing monitoring config or create default"""
        config = MonitoringConfig.query.filter_by(user_id=user_id).first()
        if not config:
            config = MonitoringManager.create_default_config(user_id)
        return config
    
    @staticmethod
    def manual_device_check(device_id: int) -> Dict:
        """Perform manual check on a specific device"""
        device = Device.query.get(device_id)
        if not device:
            return {'error': 'Device not found'}
        
        config = MonitoringManager.get_or_create_config(device.user_id)
        monitor = DeviceMonitor()
        
        # Perform ping check
        result = monitor._ping_device(device, config)
        
        # Record health check
        health_check = DeviceHealthCheck(
            device_id=device.id,
            check_type='ping',
            check_target=device.ip_address,
            status=result['status'],
            response_time=result['response_time'],
            error_message=result['error']
        )
        db.session.add(health_check)
        
        # Update status if needed
        new_status = monitor._calculate_device_status(device, result, config)
        status_change = device.update_status(
            new_status,
            trigger_type='manual',
            trigger_details='Manual device check'
        )
        
        db.session.commit()
        
        return {
            'device': device.hostname,
            'status': new_status,
            'response_time': result['response_time'],
            'error': result['error'],
            'status_changed': status_change is not None
        }


# Global monitor instance
device_monitor = DeviceMonitor()