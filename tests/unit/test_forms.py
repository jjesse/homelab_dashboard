"""
Unit tests for form validation.
"""
import pytest
from app.forms import (
    LoginForm, RegistrationForm, DeviceForm, 
    CategoryForm, SearchForm, CSVImportForm
)
from app.models import User, Category
from app import db


@pytest.mark.unit
class TestLoginForm:
    """Test LoginForm validation."""
    
    def test_valid_login_form(self, app_context, request_context):
        """Test valid login form submission."""
        form = LoginForm(data={
            'username': 'testuser',
            'password': 'validpassword'
        })
        
        assert form.validate() == True
        assert form.username.data == 'testuser'
        assert form.password.data == 'validpassword'
    
    def test_empty_username(self, app_context, request_context):
        """Test login form with empty username."""
        form = LoginForm(data={
            'username': '',
            'password': 'validpassword'
        })
        
        assert form.validate() == False
        assert 'This field is required.' in form.username.errors
    
    def test_empty_password(self, app_context, request_context):
        """Test login form with empty password."""
        form = LoginForm(data={
            'username': 'testuser',
            'password': ''
        })
        
        assert form.validate() == False
        assert 'This field is required.' in form.password.errors
    
    def test_both_fields_empty(self, app_context, request_context):
        """Test login form with both fields empty."""
        form = LoginForm(data={
            'username': '',
            'password': ''
        })
        
        assert form.validate() == False
        assert len(form.username.errors) > 0
        assert len(form.password.errors) > 0


@pytest.mark.unit
class TestRegistrationForm:
    """Test RegistrationForm validation."""
    
    def test_valid_registration_form(self, clean_db, app_context, request_context):
        """Test valid registration form submission."""
        form = RegistrationForm(data={
            'username': 'newuser',
            'email': 'newuser@example.com',
            'password': 'ValidPass123!',
            'password2': 'ValidPass123!'
        })
        
        assert form.validate() == True
    
    def test_password_mismatch(self, clean_db, app_context, request_context):
        """Test registration with mismatched passwords."""
        form = RegistrationForm(data={
            'username': 'newuser',
            'email': 'newuser@example.com',
            'password': 'ValidPass123!',
            'password2': 'DifferentPass123!'
        })
        
        assert form.validate() == False
        assert 'Field must be equal to password.' in form.password2.errors
    
    def test_duplicate_username(self, test_user, app_context, request_context):
        """Test registration with existing username."""
        form = RegistrationForm(data={
            'username': test_user.username,  # Already exists
            'email': 'different@example.com',
            'password': 'ValidPass123!',
            'password2': 'ValidPass123!'
        })
        
        assert form.validate() == False
        assert 'Please use a different username.' in form.username.errors
    
    def test_duplicate_email(self, test_user, app_context, request_context):
        """Test registration with existing email."""
        form = RegistrationForm(data={
            'username': 'differentuser',
            'email': test_user.email,  # Already exists
            'password': 'ValidPass123!',
            'password2': 'ValidPass123!'
        })
        
        assert form.validate() == False
        assert 'Please use a different email address.' in form.email.errors
    
    def test_invalid_email_format(self, clean_db, app_context, request_context):
        """Test registration with invalid email format."""
        form = RegistrationForm(data={
            'username': 'newuser',
            'email': 'invalid-email',
            'password': 'ValidPass123!',
            'password2': 'ValidPass123!'
        })
        
        assert form.validate() == False
        assert 'Invalid email address.' in form.email.errors
    
    def test_short_password(self, clean_db, app_context, request_context):
        """Test registration with short password."""
        form = RegistrationForm(data={
            'username': 'newuser',
            'email': 'newuser@example.com',
            'password': '123',
            'password2': '123'
        })
        
        assert form.validate() == False
        assert any('at least' in error.lower() for error in form.password.errors)
    
    def test_username_validation(self, clean_db, app_context, request_context):
        """Test username validation rules."""
        # Test various invalid usernames
        invalid_usernames = [
            '',  # Empty
            'a',  # Too short
            'a' * 21,  # Too long
            'user name',  # Contains space
            'user@name',  # Contains @
            'user#name'  # Contains #
        ]
        
        for username in invalid_usernames:
            form = RegistrationForm(data={
                'username': username,
                'email': 'test@example.com',
                'password': 'ValidPass123!',
                'password2': 'ValidPass123!'
            })
            assert form.validate() == False, f"Username '{username}' should be invalid"


@pytest.mark.unit
class TestDeviceForm:
    """Test DeviceForm validation."""
    
    def test_valid_device_form(self, test_category, app_context, request_context):
        """Test valid device form submission."""
        form = DeviceForm(data={
            'hostname': 'web-server-01',
            'ip_address': '192.168.1.100',
            'network_name': 'production',
            'description': 'Main web server',
            'category_id': test_category.id,
            'status': 'online'
        })
        
        assert form.validate() == True
    
    def test_invalid_hostname(self, test_category, app_context, request_context):
        """Test device form with invalid hostname."""
        invalid_hostnames = [
            '',  # Empty
            'server_with_underscore',  # Underscore not allowed
            'server with spaces',  # Spaces not allowed
            'a' * 64,  # Too long
        ]
        
        for hostname in invalid_hostnames:
            form = DeviceForm(data={
                'hostname': hostname,
                'ip_address': '192.168.1.100',
                'network_name': 'production',
                'category_id': test_category.id,
                'status': 'online'
            })
            assert form.validate() == False, f"Hostname '{hostname}' should be invalid"
    
    def test_invalid_ip_address(self, test_category, app_context, request_context):
        """Test device form with invalid IP address."""
        invalid_ips = [
            '',  # Empty
            '192.168.1',  # Incomplete
            '192.168.1.256',  # Invalid octet
            'not.an.ip',  # Not an IP
            '999.999.999.999'  # All octets invalid
        ]
        
        for ip in invalid_ips:
            form = DeviceForm(data={
                'hostname': 'valid-server',
                'ip_address': ip,
                'network_name': 'production',
                'category_id': test_category.id,
                'status': 'online'
            })
            assert form.validate() == False, f"IP '{ip}' should be invalid"
    
    def test_invalid_network_name(self, test_category, app_context, request_context):
        """Test device form with invalid network name."""
        invalid_networks = [
            '',  # Empty
            'network with spaces',  # Spaces not allowed
            'net@work',  # Special characters
            'a' * 51  # Too long
        ]
        
        for network in invalid_networks:
            form = DeviceForm(data={
                'hostname': 'valid-server',
                'ip_address': '192.168.1.100',
                'network_name': network,
                'category_id': test_category.id,
                'status': 'online'
            })
            assert form.validate() == False, f"Network '{network}' should be invalid"
    
    def test_invalid_category(self, app_context, request_context):
        """Test device form with invalid category."""
        form = DeviceForm(data={
            'hostname': 'valid-server',
            'ip_address': '192.168.1.100',
            'network_name': 'production',
            'category_id': 9999,  # Non-existent category
            'status': 'online'
        })
        
        assert form.validate() == False
        assert 'Not a valid choice' in str(form.category_id.errors)
    
    def test_invalid_status(self, test_category, app_context, request_context):
        """Test device form with invalid status."""
        form = DeviceForm(data={
            'hostname': 'valid-server',
            'ip_address': '192.168.1.100',
            'network_name': 'production',
            'category_id': test_category.id,
            'status': 'invalid_status'
        })
        
        assert form.validate() == False
        assert 'Not a valid choice' in str(form.status.errors)
    
    def test_xss_protection_in_description(self, test_category, app_context, request_context):
        """Test that form validates but description will be sanitized."""
        form = DeviceForm(data={
            'hostname': 'valid-server',
            'ip_address': '192.168.1.100',
            'network_name': 'production',
            'description': '<script>alert("xss")</script>Normal description',
            'category_id': test_category.id,
            'status': 'online'
        })
        
        # Form should validate (sanitization happens in route)
        assert form.validate() == True
        assert form.description.data == '<script>alert("xss")</script>Normal description'


@pytest.mark.unit
class TestCategoryForm:
    """Test CategoryForm validation."""
    
    def test_valid_category_form(self, clean_db, app_context, request_context):
        """Test valid category form submission."""
        form = CategoryForm(data={
            'name': 'New Category',
            'color': '#ff0000'
        })
        
        assert form.validate() == True
    
    def test_duplicate_category_name(self, test_category, app_context, request_context):
        """Test category form with duplicate name."""
        form = CategoryForm(data={
            'name': test_category.name,  # Already exists
            'color': '#00ff00'
        })
        
        assert form.validate() == False
        assert 'Category name already exists.' in form.name.errors
    
    def test_invalid_category_name(self, clean_db, app_context, request_context):
        """Test category form with invalid name."""
        invalid_names = [
            '',  # Empty
            'a' * 51,  # Too long
            'Cat@gory',  # Special characters
            '<script>alert("xss")</script>'  # XSS attempt
        ]
        
        for name in invalid_names:
            form = CategoryForm(data={
                'name': name,
                'color': '#ff0000'
            })
            assert form.validate() == False, f"Category name '{name}' should be invalid"
    
    def test_invalid_color_format(self, clean_db, app_context, request_context):
        """Test category form with invalid color format."""
        invalid_colors = [
            '',  # Empty
            'red',  # Not hex
            '#ff',  # Too short
            '#gggggg',  # Invalid hex characters
            'ff0000'  # Missing #
        ]
        
        for color in invalid_colors:
            form = CategoryForm(data={
                'name': 'Valid Category',
                'color': color
            })
            assert form.validate() == False, f"Color '{color}' should be invalid"
    
    def test_valid_color_formats(self, clean_db, app_context, request_context):
        """Test category form with valid color formats."""
        valid_colors = [
            '#ff0000',  # Red
            '#00ff00',  # Green
            '#0000ff',  # Blue
            '#ffffff',  # White
            '#000000',  # Black
            '#FF0000',  # Uppercase
        ]
        
        for color in valid_colors:
            form = CategoryForm(data={
                'name': f'Category {color}',
                'color': color
            })
            assert form.validate() == True, f"Color '{color}' should be valid"

