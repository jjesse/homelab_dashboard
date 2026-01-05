from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app import db

class User(UserMixin, db.Model):
    """User model for authentication and device ownership"""
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    is_admin = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    devices = db.relationship('Device', backref='owner', lazy=True, cascade='all, delete-orphan')
    categories = db.relationship('Category', backref='owner', lazy=True, cascade='all, delete-orphan')
    operating_systems = db.relationship('OperatingSystem', backref='owner', lazy=True, cascade='all, delete-orphan')
    
    def set_password(self, password):
        """Hash and set the user's password"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Check if provided password matches hash"""
        return check_password_hash(self.password_hash, password)
    
    def make_admin(self):
        """Make this user an administrator"""
        self.is_admin = True
        
    def remove_admin(self):
        """Remove admin privileges from this user"""
        # Prevent removing admin from last admin user
        admin_count = User.query.filter_by(is_admin=True).count()
        if admin_count <= 1 and self.is_admin:
            return False  # Cannot remove last admin
        self.is_admin = False
        return True
    
    @staticmethod
    def get_admin_count():
        """Get total number of admin users"""
        return User.query.filter_by(is_admin=True).count()
    
    @staticmethod
    def create_first_admin(username, email, password):
        """Create the first user as an admin if no users exist"""
        if User.query.count() == 0:
            user = User(username=username, email=email, is_admin=True)
            user.set_password(password)
            return user
        return None
    
    def __repr__(self):
        return f'<User {self.username}>'

class Category(db.Model):
    """Device categories with color coding"""
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    color = db.Column(db.String(7), nullable=False)  # Hex color code
    is_default = db.Column(db.Boolean, default=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)  # NULL for default categories
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    devices = db.relationship('Device', backref='category', lazy=True)
    
    def __repr__(self):
        return f'<Category {self.name}>'

class OperatingSystem(db.Model):
    """Operating system options for devices"""
    __tablename__ = 'operating_system'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    is_default = db.Column(db.Boolean, default=False)  # System-provided OS vs user-created
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)  # NULL for default OSes
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    devices = db.relationship('Device', backref='os', lazy=True)
    
    def __repr__(self):
        return f'<OperatingSystem {self.name}>'

class Device(db.Model):
    """Device model for homelab tracking"""
    id = db.Column(db.Integer, primary_key=True)
    hostname = db.Column(db.String(255), nullable=False)
    short_name = db.Column(db.String(50), nullable=True)
    ip_address = db.Column(db.String(45), nullable=False)  # Supports IPv6
    network_name = db.Column(db.String(100), nullable=True)
    device_type = db.Column(db.String(20), default='physical')  # physical or virtual
    hypervisor = db.Column(db.String(100), nullable=True)
    operating_system = db.Column(db.String(100), nullable=True)  # Operating system
    notes = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default='unknown')  # online, offline, unknown
    last_seen = db.Column(db.DateTime, nullable=True)  # Last time device was seen online
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Foreign keys
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('category.id'), nullable=False)
    os_id = db.Column(db.Integer, db.ForeignKey('operating_system.id'), nullable=True)  # Foreign key to OperatingSystem
    
    def __repr__(self):
        return f'<Device {self.hostname}>'
    
    def to_dict(self):
        """Convert device to dictionary for JSON/CSV export"""
        return {
            'hostname': self.hostname,
            'short_name': self.short_name,
            'ip_address': self.ip_address,
            'category': self.category.name if self.category else '',
            'network_name': self.network_name,
            'hypervisor': self.hypervisor,
            'status': self.status,
            'last_seen': self.last_seen.isoformat() if self.last_seen else '',
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else '',
            'updated_at': self.updated_at.isoformat() if self.updated_at else ''
        }
    
    def get_status_badge_class(self):
        """Get Bootstrap badge class for device status"""
        status_classes = {
            'online': 'success',
            'offline': 'danger',
            'unknown': 'warning'
        }
        return status_classes.get(self.status, 'secondary')
    
    def get_last_seen_display(self):
        """Get human-readable last seen time"""
        if not self.last_seen:
            return 'Never'
        
        from datetime import datetime, timedelta
        now = datetime.utcnow()
        diff = now - self.last_seen
        
        if diff.days > 7:
            return f"{diff.days} days ago"
        elif diff.days > 0:
            return f"{diff.days} day{'s' if diff.days > 1 else ''} ago"
        elif diff.seconds > 3600:
            hours = diff.seconds // 3600
            return f"{hours} hour{'s' if hours > 1 else ''} ago"
        elif diff.seconds > 60:
            minutes = diff.seconds // 60
            return f"{minutes} minute{'s' if minutes > 1 else ''} ago"
        else:
            return "Just now"
    
    def update_status(self, new_status, trigger_type='health_check', trigger_details=None):
        """Update device status and record the change in history"""
        if self.status != new_status:
            # Record status history
            status_change = DeviceStatusHistory(
                device_id=self.id,
                previous_status=self.status,
                new_status=new_status,
                trigger_type=trigger_type,
                trigger_details=trigger_details
            )
            
            # Update device status
            self.status = new_status
            if new_status == 'online':
                self.last_seen = datetime.utcnow()
            
            db.session.add(status_change)
            return status_change
        return None
    
    def get_latest_health_check(self, check_type='ping'):
        """Get the most recent health check of specified type"""
        return DeviceHealthCheck.query.filter_by(
            device_id=self.id,
            check_type=check_type
        ).order_by(DeviceHealthCheck.checked_at.desc()).first()
    
    def get_uptime_percentage(self, days=7):
        """Calculate uptime percentage over the last N days"""
        from datetime import timedelta
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(days=days)
        
        # Get status changes in the time period
        status_changes = DeviceStatusHistory.query.filter(
            DeviceStatusHistory.device_id == self.id,
            DeviceStatusHistory.changed_at >= start_time,
            DeviceStatusHistory.changed_at <= end_time
        ).order_by(DeviceStatusHistory.changed_at).all()
        
        if not status_changes:
            # No status changes, use current status for entire period
            if self.status == 'online':
                return 100.0
            else:
                return 0.0
        
        total_seconds = (end_time - start_time).total_seconds()
        uptime_seconds = 0
        
        # Calculate uptime based on status changes
        current_status = self.status
        current_time = end_time
        
        for change in reversed(status_changes):
            if current_status == 'online':
                uptime_seconds += (current_time - change.changed_at).total_seconds()
            current_status = change.previous_status or 'unknown'
            current_time = change.changed_at
        
        # Handle remaining time from start to first change
        if current_status == 'online' and current_time > start_time:
            uptime_seconds += (current_time - start_time).total_seconds()
        
        return (uptime_seconds / total_seconds) * 100.0 if total_seconds > 0 else 0.0
    
    def get_average_response_time(self, hours=24):
        """Get average response time over the last N hours"""
        from datetime import timedelta
        cutoff_time = datetime.utcnow() - timedelta(hours=hours)
        
        health_checks = DeviceHealthCheck.query.filter(
            DeviceHealthCheck.device_id == self.id,
            DeviceHealthCheck.checked_at >= cutoff_time,
            DeviceHealthCheck.status == 'success',
            DeviceHealthCheck.response_time.isnot(None)
        ).all()
        
        if not health_checks:
            return None
        
        total_time = sum(check.response_time for check in health_checks)
        return total_time / len(health_checks)


class MonitoringConfig(db.Model):
    """Configuration settings for device monitoring"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    
    # Monitoring intervals (in seconds)
    ping_interval = db.Column(db.Integer, default=60)  # Ping every 60 seconds
    health_check_interval = db.Column(db.Integer, default=300)  # Health check every 5 minutes
    
    # Alert thresholds
    offline_threshold = db.Column(db.Integer, default=3)  # Consider offline after 3 failed pings
    alert_enabled = db.Column(db.Boolean, default=True)
    email_alerts = db.Column(db.Boolean, default=False)
    
    # Monitoring settings
    ping_timeout = db.Column(db.Integer, default=5)  # 5 second ping timeout
    concurrent_checks = db.Column(db.Integer, default=10)  # Max concurrent health checks
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = db.relationship('User', backref=db.backref('monitoring_config', uselist=False))
    
    def __repr__(self):
        return f'<MonitoringConfig user={self.user_id}>'


class DeviceHealthCheck(db.Model):
    """Individual health check results for devices"""
    id = db.Column(db.Integer, primary_key=True)
    device_id = db.Column(db.Integer, db.ForeignKey('device.id'), nullable=False)
    
    # Check details
    check_type = db.Column(db.String(20), nullable=False)  # ping, port, http, ssh
    check_target = db.Column(db.String(255), nullable=True)  # target address/port/url
    
    # Results
    status = db.Column(db.String(20), nullable=False)  # success, failed, timeout, error
    response_time = db.Column(db.Float, nullable=True)  # Response time in milliseconds
    error_message = db.Column(db.Text, nullable=True)
    
    # Timing
    checked_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    device = db.relationship('Device', backref='health_checks')
    
    def __repr__(self):
        return f'<HealthCheck {self.device_id}:{self.check_type}={self.status}>'


class DeviceStatusHistory(db.Model):
    """Historical status changes for devices"""
    id = db.Column(db.Integer, primary_key=True)
    device_id = db.Column(db.Integer, db.ForeignKey('device.id'), nullable=False)
    
    # Status information
    previous_status = db.Column(db.String(20), nullable=True)
    new_status = db.Column(db.String(20), nullable=False)
    
    # Change details
    trigger_type = db.Column(db.String(20), nullable=False)  # health_check, manual, import
    trigger_details = db.Column(db.Text, nullable=True)  # Additional context
    
    # Timing
    changed_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    device = db.relationship('Device', backref='status_history')
    
    def __repr__(self):
        return f'<StatusHistory {self.device_id}: {self.previous_status}->{self.new_status}>'
    
    def get_uptime_duration(self):
        """Calculate uptime duration if this was an online period"""
        if self.new_status != 'offline':
            return None
            
        # Find the previous online status change
        previous_online = DeviceStatusHistory.query.filter_by(
            device_id=self.device_id,
            new_status='online'
        ).filter(
            DeviceStatusHistory.changed_at < self.changed_at
        ).order_by(DeviceStatusHistory.changed_at.desc()).first()
        
        if previous_online:
            return self.changed_at - previous_online.changed_at
        return None


class DeviceUptimeStats(db.Model):
    """Aggregated uptime statistics for devices"""
    id = db.Column(db.Integer, primary_key=True)
    device_id = db.Column(db.Integer, db.ForeignKey('device.id'), nullable=False)
    
    # Time period
    period_start = db.Column(db.DateTime, nullable=False)
    period_end = db.Column(db.DateTime, nullable=False)
    period_type = db.Column(db.String(10), nullable=False)  # daily, weekly, monthly
    
    # Statistics
    total_uptime_seconds = db.Column(db.Integer, default=0)
    total_downtime_seconds = db.Column(db.Integer, default=0)
    uptime_percentage = db.Column(db.Float, default=0.0)
    
    # Counters
    online_count = db.Column(db.Integer, default=0)
    offline_count = db.Column(db.Integer, default=0)
    status_changes = db.Column(db.Integer, default=0)
    
    # Response time statistics
    avg_response_time = db.Column(db.Float, nullable=True)
    min_response_time = db.Column(db.Float, nullable=True)
    max_response_time = db.Column(db.Float, nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    device = db.relationship('Device', backref='uptime_stats')
    
    def __repr__(self):
        return f'<UptimeStats {self.device_id}:{self.period_type} {self.uptime_percentage:.1f}%>'


class NetworkConnection(db.Model):
    """Network-to-network connection relationships for topology visualization"""
    __tablename__ = 'network_connections'
    
    id = db.Column(db.Integer, primary_key=True)
    source_network = db.Column(db.String(100), nullable=False)
    target_network = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(255), nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<NetworkConnection {self.source_network} → {self.target_network}>'
    
    def to_dict(self):
        """Convert to dictionary for API responses"""
        return {
            'id': self.id,
            'source_network': self.source_network,
            'target_network': self.target_network,
            'description': self.description,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }