from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileRequired, FileAllowed
from wtforms import StringField, PasswordField, SubmitField, SelectField, TextAreaField, IntegerField, BooleanField
from wtforms.validators import DataRequired, Email, Length, IPAddress, EqualTo, ValidationError
from app.models import User, Category, OperatingSystem
from app.security import (
    validate_hostname, validate_ip_address, validate_network_name, 
    validate_category_name, validate_hex_color, validate_notes,
    sanitize_text
)
import csv
import io

class LoginForm(FlaskForm):
    """User login form"""
    username = StringField('Username', validators=[DataRequired(), Length(min=3, max=80)])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Sign In')

class RegistrationForm(FlaskForm):
    """User registration form"""
    username = StringField('Username', validators=[
        DataRequired(), 
        Length(min=3, max=80, message='Username must be between 3 and 80 characters')
    ])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[
        DataRequired(),
        Length(min=6, message='Password must be at least 6 characters long')
    ])
    password2 = PasswordField('Repeat Password', validators=[
        DataRequired(),
        EqualTo('password', message='Passwords must match')
    ])
    submit = SubmitField('Register')
    
    def validate_username(self, username):
        """Check if username is already taken"""
        user = User.query.filter_by(username=username.data).first()
        if user:
            raise ValidationError('Username already taken. Please choose a different one.')
    
    def validate_email(self, email):
        """Check if email is already registered"""
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError('Email already registered. Please use a different email address.')

class DeviceForm(FlaskForm):
    """Device creation and editing form"""
    hostname = StringField('Hostname', validators=[
        DataRequired(),
        Length(min=1, max=255, message='Hostname must be between 1 and 255 characters')
    ])
    short_name = StringField('Short Name', validators=[
        Length(max=50, message='Short name cannot exceed 50 characters')
    ])
    ip_address = StringField('IP Address', validators=[
        DataRequired(),
        IPAddress(message='Please enter a valid IP address')
    ])
    category_id = SelectField('Category', coerce=int, validators=[DataRequired()])
    network_name = StringField('Network Name', validators=[
        Length(max=100, message='Network name cannot exceed 100 characters')
    ])
    device_type = SelectField('Device Type', choices=[
        ('physical', 'Physical'),
        ('virtual', 'Virtual')
    ], default='physical')
    hypervisor = StringField('Hypervisor', validators=[
        Length(max=100, message='Hypervisor cannot exceed 100 characters')
    ])
    os_id = SelectField('Operating System', coerce=int, validators=[])
    status = SelectField('Status', choices=[
        ('online', 'Online'),
        ('offline', 'Offline'),
        ('unknown', 'Unknown')
    ], default='unknown')
    notes = TextAreaField('Notes', validators=[
        Length(max=5000, message='Notes cannot exceed 5000 characters')
    ])
    submit = SubmitField('Save Device')
    
    def validate_hostname(self, hostname):
        """Validate hostname with security checks"""
        if hostname.data:
            is_valid, result = validate_hostname(hostname.data)
            if not is_valid:
                raise ValidationError(result)
            hostname.data = result
    
    def validate_ip_address(self, ip_address):
        """Validate IP address with security checks"""
        if ip_address.data:
            is_valid, result = validate_ip_address(ip_address.data)
            if not is_valid:
                raise ValidationError(result)
            ip_address.data = result
    
    def validate_network_name(self, network_name):
        """Validate network name with security checks"""
        if network_name.data:
            is_valid, result = validate_network_name(network_name.data)
            if not is_valid:
                raise ValidationError(result)
            network_name.data = result
    
    def validate_notes(self, notes):
        """Validate notes with security checks"""
        if notes.data:
            is_valid, result = validate_notes(notes.data)
            if not is_valid:
                raise ValidationError(result)
            notes.data = result
    
    def __init__(self, user_id=None, *args, **kwargs):
        super(DeviceForm, self).__init__(*args, **kwargs)
        if user_id:
            # Load categories for the current user (including default categories)
            self.category_id.choices = [
                (c.id, c.name) for c in Category.query.filter(
                    (Category.user_id == user_id) | (Category.is_default == True)
                ).order_by(Category.name).all()
            ]
            
            # Load operating systems for the current user (including default OSes)
            self.os_id.choices = [(0, 'Select OS')] + [
                (os.id, os.name) for os in OperatingSystem.query.filter(
                    (OperatingSystem.user_id == user_id) | (OperatingSystem.is_default == True)
                ).order_by(OperatingSystem.name).all()
            ]
        else:
            self.category_id.choices = []
            self.os_id.choices = [(0, 'Select OS')]

class CategoryForm(FlaskForm):
    """Category creation and editing form"""
    name = StringField('Category Name', validators=[
        DataRequired(),
        Length(min=1, max=50, message='Category name must be between 1 and 50 characters')
    ])
    color = StringField('Color', validators=[
        DataRequired(),
        Length(min=7, max=7, message='Color must be a valid hex color code (e.g., #FF0000)')
    ])
    submit = SubmitField('Save Category')
    
    def validate_name(self, name):
        """Validate category name with security checks"""
        if name.data:
            is_valid, result = validate_category_name(name.data)
            if not is_valid:
                raise ValidationError(result)
            name.data = result
    
    def validate_color(self, color):
        """Validate hex color format with security checks"""
        if color.data:
            is_valid, result = validate_hex_color(color.data)
            if not is_valid:
                raise ValidationError(result)
            color.data = result

class OperatingSystemForm(FlaskForm):
    """Operating system creation and editing form"""
    name = StringField('Operating System Name', validators=[
        DataRequired(),
        Length(min=1, max=100, message='OS name must be between 1 and 100 characters')
    ])
    submit = SubmitField('Save Operating System')
    
    def validate_name(self, name):
        """Validate OS name with basic security checks"""
        if name.data:
            # Basic sanitization - remove any potentially harmful characters
            sanitized = name.data.strip()
            if sanitized != name.data:
                name.data = sanitized

class SearchForm(FlaskForm):
    """Device search form"""
    search_term = StringField('Search', validators=[Length(max=100)])
    category_filter = SelectField('Filter by Category', coerce=int)
    submit = SubmitField('Search')
    
    def __init__(self, user_id=None, *args, **kwargs):
        super(SearchForm, self).__init__(*args, **kwargs)
        if user_id:
            # Add "All Categories" option
            choices = [(0, 'All Categories')]
            # Add user's categories (including defaults)
            choices.extend([
                (c.id, c.name) for c in Category.query.filter(
                    (Category.user_id == user_id) | (Category.is_default == True)
                ).order_by(Category.name).all()
            ])
            self.category_filter.choices = choices
        else:
            self.category_filter.choices = [(0, 'All Categories')]

class CSVImportForm(FlaskForm):
    """CSV file import form"""
    csv_file = FileField('CSV File', validators=[
        FileRequired(message='Please select a CSV file'),
        FileAllowed(['csv'], message='Only CSV files are allowed')
    ])
    submit = SubmitField('Import CSV')
    
    def validate_csv_file(self, csv_file):
        """Validate CSV file format and headers"""
        if not csv_file.data:
            return
        
        try:
            # Read the file content
            csv_data = csv_file.data.read()
            csv_file.data.seek(0)  # Reset file pointer
            
            # Decode if necessary
            if isinstance(csv_data, bytes):
                csv_data = csv_data.decode('utf-8')
            
            # Check if it has proper CSV headers
            reader = csv.DictReader(io.StringIO(csv_data))
            
            required_headers = ['Hostname', 'IP Address']
            optional_headers = ['Short Name', 'Category', 'Network Name', 'Hypervisor', 'Operating System', 'Notes']
            
            # Check if required headers exist
            headers = [h.strip() for h in reader.fieldnames or []]
            missing_headers = [h for h in required_headers if h not in headers]
            
            if missing_headers:
                raise ValidationError(f'Missing required headers: {", ".join(missing_headers)}')
                
        except Exception as e:
            raise ValidationError(f'Invalid CSV file: {str(e)}')


class MonitoringConfigForm(FlaskForm):
    """Monitoring configuration form"""
    
    ping_interval = IntegerField('Ping Interval (seconds)', validators=[
        DataRequired(),
    ], default=60, description='How often to ping devices (minimum: 30 seconds)')
    
    health_check_interval = IntegerField('Health Check Interval (seconds)', validators=[
        DataRequired(),
    ], default=300, description='How often to perform detailed health checks (minimum: 300 seconds)')
    
    offline_threshold = IntegerField('Offline Threshold', validators=[
        DataRequired(),
    ], default=3, description='Number of failed pings before marking device as offline')
    
    alert_enabled = BooleanField('Enable Alerts', default=True, 
                                description='Enable alert notifications for device status changes')
    
    email_alerts = BooleanField('Email Alerts', default=False,
                               description='Send email notifications (requires email configuration)')
    
    ping_timeout = IntegerField('Ping Timeout (seconds)', validators=[
        DataRequired(),
    ], default=5, description='Timeout for individual ping operations')
    
    concurrent_checks = IntegerField('Concurrent Checks', validators=[
        DataRequired(),
    ], default=10, description='Maximum number of simultaneous health checks')
    
    submit = SubmitField('Update Configuration')
    
    def validate_ping_interval(self, ping_interval):
        """Validate ping interval is reasonable"""
        if ping_interval.data < 30:
            raise ValidationError('Ping interval must be at least 30 seconds')
        if ping_interval.data > 3600:
            raise ValidationError('Ping interval cannot exceed 1 hour')
    
    def validate_health_check_interval(self, health_check_interval):
        """Validate health check interval is reasonable"""
        if health_check_interval.data < 300:
            raise ValidationError('Health check interval must be at least 5 minutes')
        if health_check_interval.data > 86400:
            raise ValidationError('Health check interval cannot exceed 24 hours')
    
    def validate_offline_threshold(self, offline_threshold):
        """Validate offline threshold is reasonable"""
        if offline_threshold.data < 1:
            raise ValidationError('Offline threshold must be at least 1')
        if offline_threshold.data > 10:
            raise ValidationError('Offline threshold cannot exceed 10')
    
    def validate_ping_timeout(self, ping_timeout):
        """Validate ping timeout is reasonable"""
        if ping_timeout.data < 1:
            raise ValidationError('Ping timeout must be at least 1 second')
        if ping_timeout.data > 30:
            raise ValidationError('Ping timeout cannot exceed 30 seconds')
    
    def validate_concurrent_checks(self, concurrent_checks):
        """Validate concurrent checks limit"""
        if concurrent_checks.data < 1:
            raise ValidationError('Concurrent checks must be at least 1')
        if concurrent_checks.data > 50:
            raise ValidationError('Concurrent checks cannot exceed 50')

class NetworkConnectionForm(FlaskForm):
    """Form for creating/editing network-to-network connections"""
    source_network = StringField('Source Network', validators=[
        DataRequired(message='Source network is required'),
        Length(max=100, message='Network name cannot exceed 100 characters')
    ])
    target_network = StringField('Target Network', validators=[
        DataRequired(message='Target network is required'),
        Length(max=100, message='Network name cannot exceed 100 characters')
    ])
    description = TextAreaField('Description (Optional)', validators=[
        Length(max=255, message='Description cannot exceed 255 characters')
    ])
    submit = SubmitField('Save Connection')
    
    def validate_source_network(self, source_network):
        """Validate source network name"""
        validate_network_name(source_network.data)
        
    def validate_target_network(self, target_network):
        """Validate target network name and ensure it's different from source"""
        validate_network_name(target_network.data)
        if hasattr(self, 'source_network') and target_network.data == self.source_network.data:
            raise ValidationError('Target network must be different from source network')
