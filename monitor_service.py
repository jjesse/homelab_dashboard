#!/usr/bin/env python3
"""
Homelab Device Monitoring Service

This script runs the real-time device monitoring service as a standalone process.
It can be used to start/stop/restart the monitoring system independently of the web application.
"""

import os
import sys
import signal
import logging
import argparse
from pathlib import Path

# Add the project root to the Python path
project_root = Path(__file__).parent.absolute()
sys.path.insert(0, str(project_root))

from app import create_app
from app.monitoring import device_monitor
from app.models import MonitoringConfig


def setup_logging(level=logging.INFO):
    """Set up logging configuration"""
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler('monitoring.log')
        ]
    )


def signal_handler(signum, frame):
    """Handle shutdown signals gracefully"""
    print(f"\nReceived signal {signum}, shutting down monitoring service...")
    device_monitor.stop_monitoring()
    sys.exit(0)


def start_monitoring_service(debug=False):
    """Start the device monitoring service"""
    # Set up logging
    log_level = logging.DEBUG if debug else logging.INFO
    setup_logging(log_level)
    
    logger = logging.getLogger(__name__)
    logger.info("Starting Homelab Device Monitoring Service")
    
    # Create Flask app context
    app = create_app()
    
    with app.app_context():
        # Initialize monitoring
        device_monitor.init_app(app)
        
        # Check if any monitoring configs exist
        config_count = MonitoringConfig.query.count()
        logger.info(f"Found {config_count} monitoring configurations")
        
        if config_count == 0:
            logger.warning("No monitoring configurations found. Users need to access the web interface to enable monitoring.")
        
        # Set up signal handlers
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        # Start monitoring
        device_monitor.start_monitoring()
        
        try:
            # Keep the main thread alive
            logger.info("Monitoring service started. Press Ctrl+C to stop.")
            while device_monitor.running:
                # Print status every 5 minutes
                import time
                time.sleep(300)
                
                stats = device_monitor.get_monitoring_stats()
                logger.info(f"Monitoring stats: {stats}")
                
        except KeyboardInterrupt:
            logger.info("Received keyboard interrupt")
        finally:
            device_monitor.stop_monitoring()
            logger.info("Monitoring service stopped")


def check_monitoring_status():
    """Check the current monitoring status"""
    app = create_app()
    
    with app.app_context():
        configs = MonitoringConfig.query.all()
        
        print(f"Monitoring Configurations: {len(configs)}")
        print("-" * 40)
        
        for config in configs:
            print(f"User ID: {config.user_id}")
            print(f"Ping Interval: {config.ping_interval}s")
            print(f"Health Check Interval: {config.health_check_interval}s")
            print(f"Offline Threshold: {config.offline_threshold}")
            print(f"Alerts Enabled: {config.alert_enabled}")
            print()
        
        if device_monitor.running:
            stats = device_monitor.get_monitoring_stats()
            print("Service Status: RUNNING")
            print(f"Total Checks: {stats['total_checks_performed']}")
            print(f"Failed Checks: {stats['failed_checks']}")
            print(f"Success Rate: {stats['success_rate']:.1f}%")
        else:
            print("Service Status: STOPPED")


def test_device_ping(device_id=None, user_id=None):
    """Test device connectivity"""
    from app.models import Device
    from app.monitoring import MonitoringManager
    
    app = create_app()
    
    with app.app_context():
        if device_id:
            result = MonitoringManager.manual_device_check(device_id)
            print(f"Manual check result: {result}")
        elif user_id:
            devices = Device.query.filter_by(user_id=user_id).all()
            print(f"Testing {len(devices)} devices for user {user_id}")
            
            for device in devices:
                result = MonitoringManager.manual_device_check(device.id)
                print(f"{device.hostname} ({device.ip_address}): {result}")
        else:
            print("Please specify either --device-id or --user-id")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='Homelab Device Monitoring Service')
    parser.add_argument('command', choices=['start', 'status', 'test'], 
                       help='Command to execute')
    parser.add_argument('--debug', action='store_true', 
                       help='Enable debug logging')
    parser.add_argument('--device-id', type=int,
                       help='Device ID for testing (use with test command)')
    parser.add_argument('--user-id', type=int,
                       help='User ID for testing (use with test command)')
    
    args = parser.parse_args()
    
    if args.command == 'start':
        start_monitoring_service(debug=args.debug)
    elif args.command == 'status':
        check_monitoring_status()
    elif args.command == 'test':
        test_device_ping(device_id=args.device_id, user_id=args.user_id)


if __name__ == '__main__':
    main()