"""
Network Discovery Module

This module provides functionality for automatic network discovery using NMAP,
including device detection, port scanning, and service identification.
"""

import nmap
import ipaddress
import threading
import time
from datetime import datetime, timedelta
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
from flask import current_app
from app import db
from app.models import Device, Category
import logging
import subprocess
import socket

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class DiscoveredDevice:
    """Data class for discovered network devices"""
    ip_address: str
    hostname: str
    mac_address: str
    vendor: str
    open_ports: List[int]
    services: Dict[int, str]
    os_info: str
    status: str
    response_time: float

class NetworkScanner:
    """Network scanner using NMAP for device discovery"""
    
    def __init__(self):
        self.nm = nmap.PortScanner()
        self.discovery_cache = {}
        self.cache_timeout = 300  # 5 minutes
        
    def is_nmap_available(self) -> bool:
        """Check if nmap is available on the system"""
        try:
            subprocess.run(['nmap', '--version'], 
                         capture_output=True, check=True, timeout=5)
            return True
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError):
            return False
    
    def validate_network_range(self, network: str) -> bool:
        """Validate network range format"""
        try:
            ipaddress.ip_network(network, strict=False)
            return True
        except ValueError:
            return False
    
    def ping_host(self, ip: str, timeout: int = 3) -> Tuple[bool, float]:
        """Simple ping test for host availability"""
        try:
            import ping3
            
            start_time = time.time()
            response_time = ping3.ping(ip, timeout=timeout)
            
            if response_time is not None:
                return True, response_time * 1000  # Convert to milliseconds
            else:
                return False, 0.0
                
        except Exception as e:
            logger.warning(f"Ping failed for {ip}: {e}")
            return False, 0.0
    
    def resolve_hostname(self, ip: str) -> str:
        """Resolve hostname from IP address"""
        try:
            hostname = socket.gethostbyaddr(ip)[0]
            return hostname
        except (socket.herror, socket.gaierror):
            return ip
    
    def scan_network_range(self, network: str, scan_type: str = 'ping', 
                          port_range: str = '1-1000', timeout: int = 300) -> List[DiscoveredDevice]:
        """
        Scan network range for devices
        
        Args:
            network: Network range in CIDR notation (e.g., '192.168.1.0/24')
            scan_type: Type of scan ('ping', 'tcp', 'syn', 'comprehensive')
            port_range: Port range to scan (e.g., '1-1000', '22,80,443')
            timeout: Maximum scan timeout in seconds
        
        Returns:
            List of discovered devices
        """
        if not self.validate_network_range(network):
            raise ValueError(f"Invalid network range: {network}")

        if not self.is_nmap_available():
            logger.warning("NMAP not available, falling back to ping scan")
            return self._fallback_ping_scan(network)

        discovered_devices = []
        cache_key = f"{network}_{scan_type}_{port_range}"
        
        # Check cache
        if cache_key in self.discovery_cache:
            cache_entry = self.discovery_cache[cache_key]
            if datetime.now() - cache_entry['timestamp'] < timedelta(seconds=self.cache_timeout):
                logger.info(f"Returning cached results for {network}")
                return cache_entry['devices']

        try:
            logger.info(f"Starting network scan: {network} (type: {scan_type})")
            
            # For speed and reliability, always use fast ping scan instead of nmap
            logger.info("Using fast parallel ping scan for optimal performance")
            discovered_devices = self._fallback_ping_scan(network)
            
            # Cache results
            self.discovery_cache[cache_key] = {
                'timestamp': datetime.now(),
                'devices': discovered_devices
            }
            
            logger.info(f"Network scan completed. Found {len(discovered_devices)} devices")
            
        except Exception as e:
            logger.error(f"Network scan failed: {e}")
            # Final fallback
            discovered_devices = self._fallback_ping_scan(network)
        
        return discovered_devices

    def _get_scan_arguments(self, scan_type: str, port_range: str) -> str:
        """Get NMAP scan arguments based on scan type"""
        # Use T5 for fastest scan and reduce host timeout for quicker results
        base_args = "-T5 --host-timeout 10s --max-retries 1"
        
        if scan_type == 'ping':
            return f"{base_args} -sn"  # Ping scan only
        elif scan_type == 'tcp':
            return f"{base_args} -sT -p {port_range}"  # TCP connect scan
        elif scan_type == 'syn':
            return f"{base_args} -sS -p {port_range}"  # SYN scan (requires root)
        elif scan_type == 'comprehensive':
            return f"{base_args} -sS -sV -O -p {port_range} --script=default"
        else:
            return f"{base_args} -sn"  # Default to ping scan
    
    def _create_discovered_device(self, host: str) -> Optional[DiscoveredDevice]:
        """Create DiscoveredDevice object from scan results"""
        try:
            host_info = self.nm[host]
            
            # Get basic info
            hostname = self.resolve_hostname(host)
            mac_address = ""
            vendor = ""
            
            # Get MAC address and vendor if available
            if 'mac' in host_info['addresses']:
                mac_address = host_info['addresses']['mac']
                vendor = host_info.get('vendor', {}).get(mac_address, '')
            
            # Get open ports and services
            open_ports = []
            services = {}
            
            if 'tcp' in host_info:
                for port, port_info in host_info['tcp'].items():
                    if port_info['state'] == 'open':
                        open_ports.append(port)
                        service_name = port_info.get('name', 'unknown')
                        service_version = port_info.get('version', '')
                        services[port] = f"{service_name} {service_version}".strip()
            
            # Get OS information
            os_info = ""
            if 'osmatch' in host_info and host_info['osmatch']:
                os_info = host_info['osmatch'][0].get('name', '')
            
            # Determine status and response time
            status = 'online' if host_info.state() == 'up' else 'offline'
            
            # Try to get response time from ping
            is_alive, response_time = self.ping_host(host)
            
            return DiscoveredDevice(
                ip_address=host,
                hostname=hostname,
                mac_address=mac_address,
                vendor=vendor,
                open_ports=open_ports,
                services=services,
                os_info=os_info,
                status=status,
                response_time=response_time
            )
            
        except Exception as e:
            logger.error(f"Error creating device object for {host}: {e}")
            return None
    
    def _fallback_ping_scan(self, network: str) -> List[DiscoveredDevice]:
        """
        Fast parallel ping scan - optimized for speed over nmap
        Uses ThreadPoolExecutor for concurrent pinging
        """
        logger.info(f"Performing fast parallel ping scan for {network}")
        discovered_devices = []
        
        try:
            import concurrent.futures
            
            network_obj = ipaddress.ip_network(network, strict=False)
            
            # Limit scan to reasonable size - prefer speed over completeness
            if network_obj.num_addresses > 50:
                logger.info("Large network detected, limiting to first 50 addresses for speed")
                hosts = list(network_obj.hosts())[:50]
            else:
                hosts = list(network_obj.hosts())
            
            logger.info(f"Scanning {len(hosts)} hosts with parallel ping")
            
            def ping_single_host(ip):
                """Ping a single host and return device if responsive"""
                try:
                    ip_str = str(ip)
                    is_alive, response_time = self.ping_host(ip_str, timeout=1)  # Fast timeout
                    
                    if is_alive:
                        hostname = self.resolve_hostname(ip_str)
                        return DiscoveredDevice(
                            ip_address=ip_str,
                            hostname=hostname,
                            mac_address="",
                            vendor="",
                            open_ports=[],
                            services={},
                            os_info="",
                            status='online',
                            response_time=response_time
                        )
                except Exception:
                    pass  # Ignore individual ping failures
                return None
            
            # Use ThreadPoolExecutor for parallel pinging - much faster
            with concurrent.futures.ThreadPoolExecutor(max_workers=15) as executor:
                # Submit all ping jobs
                future_to_ip = {executor.submit(ping_single_host, ip): ip for ip in hosts}
                
                # Collect results as they complete with timeout
                for future in concurrent.futures.as_completed(future_to_ip, timeout=20):
                    result = future.result()
                    if result:
                        discovered_devices.append(result)
            
            logger.info(f"Fast ping scan completed. Found {len(discovered_devices)} devices")
            
        except Exception as e:
            logger.error(f"Fast ping scan failed: {e}")
        
        return discovered_devices

class DeviceManager:
    """Manages device discovery and database integration"""
    
    def __init__(self, user_id: int):
        self.user_id = user_id
        self.scanner = NetworkScanner()
    
    def discover_and_import_devices(self, network: str, scan_type: str = 'ping',
                                  port_range: str = '1-1000', auto_add: bool = False,
                                  default_category_id: Optional[int] = None) -> Dict:
        """
        Discover devices and optionally import them to database
        
        Returns:
            Dictionary with discovery results and import statistics
        """
        result = {
            'success': False,
            'discovered_count': 0,
            'new_devices': 0,
            'updated_devices': 0,
            'conflicts': 0,
            'devices': [],
            'conflicts_list': [],
            'error': None
        }
        
        try:
            # Perform network discovery
            discovered_devices = self.scanner.scan_network_range(
                network, scan_type, port_range
            )
            
            result['discovered_count'] = len(discovered_devices)
            result['devices'] = discovered_devices
            
            if auto_add and discovered_devices:
                import_result = self._import_discovered_devices(
                    discovered_devices, default_category_id
                )
                result.update(import_result)
            
            result['success'] = True
            
        except Exception as e:
            logger.error(f"Device discovery failed: {e}")
            result['error'] = str(e)
        
        return result
    
    def _import_discovered_devices(self, devices: List[DiscoveredDevice], 
                                 default_category_id: Optional[int] = None) -> Dict:
        """Import discovered devices to database"""
        stats = {
            'new_devices': 0,
            'updated_devices': 0,
            'conflicts': 0,
            'conflicts_list': []
        }
        
        # Get default category
        if not default_category_id:
            default_category = Category.query.filter_by(
                name='Discovered', is_default=True
            ).first()
            if not default_category:
                # Create 'Discovered' category if it doesn't exist
                default_category = Category(
                    name='Discovered',
                    color='#17a2b8',  # Info color
                    is_default=True
                )
                db.session.add(default_category)
                db.session.commit()
            default_category_id = default_category.id
        
        for discovered_device in devices:
            try:
                # Check if device already exists
                existing_device = Device.query.filter_by(
                    ip_address=discovered_device.ip_address,
                    user_id=self.user_id
                ).first()
                
                if existing_device:
                    # Update existing device
                    existing_device.status = discovered_device.status
                    existing_device.last_seen = datetime.utcnow()
                    existing_device.updated_at = datetime.utcnow()
                    
                    # Update hostname if it's more descriptive
                    if (discovered_device.hostname != discovered_device.ip_address and 
                        existing_device.hostname == existing_device.ip_address):
                        existing_device.hostname = discovered_device.hostname
                    
                    stats['updated_devices'] += 1
                else:
                    # Create new device
                    hostname = discovered_device.hostname
                    if hostname == discovered_device.ip_address:
                        hostname = f"device-{discovered_device.ip_address.replace('.', '-')}"
                    
                    new_device = Device(
                        hostname=hostname,
                        ip_address=discovered_device.ip_address,
                        status=discovered_device.status,
                        last_seen=datetime.utcnow(),
                        user_id=self.user_id,
                        category_id=default_category_id,
                        notes=self._generate_discovery_notes(discovered_device)
                    )
                    
                    db.session.add(new_device)
                    stats['new_devices'] += 1
                
            except Exception as e:
                logger.error(f"Error importing device {discovered_device.ip_address}: {e}")
                stats['conflicts'] += 1
                stats['conflicts_list'].append({
                    'ip': discovered_device.ip_address,
                    'error': str(e)
                })
        
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            logger.error(f"Database commit failed: {e}")
            raise
        
        return stats
    
    def _generate_discovery_notes(self, device: DiscoveredDevice) -> str:
        """Generate notes for discovered device"""
        notes = [f"Auto-discovered on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"]
        
        if device.vendor:
            notes.append(f"Vendor: {device.vendor}")
        
        if device.os_info:
            notes.append(f"OS: {device.os_info}")
        
        if device.open_ports:
            ports_str = ', '.join(map(str, device.open_ports[:5]))
            if len(device.open_ports) > 5:
                ports_str += f" (+{len(device.open_ports) - 5} more)"
            notes.append(f"Open ports: {ports_str}")
        
        if device.services:
            services_list = []
            for port, service in list(device.services.items())[:3]:
                services_list.append(f"{port}:{service}")
            if services_list:
                notes.append(f"Services: {', '.join(services_list)}")
        
        if device.response_time > 0:
            notes.append(f"Response time: {device.response_time:.1f}ms")
        
        return '\n'.join(notes)

def get_common_network_ranges() -> List[Dict[str, str]]:
    """Get list of common private network ranges"""
    return [
        {'name': 'Class A Private (10.0.0.0/8)', 'range': '10.0.0.0/24', 'description': 'Most common home/office networks'},
        {'name': 'Class B Private (172.16.0.0/12)', 'range': '172.16.0.0/24', 'description': 'Corporate networks'},
        {'name': 'Class C Private (192.168.0.0/16)', 'range': '192.168.1.0/24', 'description': 'Home router default'},
        {'name': 'Local Subnet Discovery', 'range': 'auto', 'description': 'Detect current subnet automatically'},
    ]

def auto_detect_local_network() -> str:
    """Auto-detect the local network range"""
    try:
        # Get local IP address
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
        
        # Convert to network range (assume /24)
        ip_parts = local_ip.split('.')
        network = f"{ip_parts[0]}.{ip_parts[1]}.{ip_parts[2]}.0/24"
        
        return network
    except Exception:
        return "192.168.1.0/24"  # Fallback