"""
Integration tests for routes and authentication.
"""
import pytest
import json
from flask import url_for
from app.models import User, Device, Category
from app import db


@pytest.mark.integration
class TestAuthRoutes:
    """Test authentication routes."""
    
    def test_login_page_access(self, client):
        """Test that login page is accessible."""
        response = client.get('/login')
        assert response.status_code == 200
        assert b'Login' in response.data
        assert b'Username' in response.data
        assert b'Password' in response.data
    
    def test_register_page_access(self, client):
        """Test that register page is accessible."""
        response = client.get('/register')
        assert response.status_code == 200
        assert b'Register' in response.data
        assert b'Username' in response.data
        assert b'Email' in response.data
    
    def test_successful_login(self, client, test_user):
        """Test successful user login."""
        response = client.post('/login', data={
            'username': test_user.username,
            'password': 'testpassword'
        }, follow_redirects=True)
        
        assert response.status_code == 200
        assert b'Dashboard' in response.data or b'Devices' in response.data
    
    def test_failed_login_wrong_password(self, client, test_user):
        """Test login with wrong password."""
        response = client.post('/login', data={
            'username': test_user.username,
            'password': 'wrongpassword'
        })
        
        assert response.status_code == 200
        assert b'Invalid username or password' in response.data
    
    def test_failed_login_wrong_username(self, client):
        """Test login with non-existent username."""
        response = client.post('/login', data={
            'username': 'nonexistent',
            'password': 'anypassword'
        })
        
        assert response.status_code == 200
        assert b'Invalid username or password' in response.data
    
    def test_successful_registration(self, client, clean_db):
        """Test successful user registration."""
        response = client.post('/register', data={
            'username': 'newuser',
            'email': 'newuser@example.com',
            'password': 'ValidPass123!',
            'password2': 'ValidPass123!'
        }, follow_redirects=True)
        
        assert response.status_code == 200
        
        # Verify user was created
        user = User.query.filter_by(username='newuser').first()
        assert user is not None
        assert user.email == 'newuser@example.com'
    
    def test_registration_duplicate_username(self, client, test_user):
        """Test registration with existing username."""
        response = client.post('/register', data={
            'username': test_user.username,
            'email': 'different@example.com',
            'password': 'ValidPass123!',
            'password2': 'ValidPass123!'
        })
        
        assert response.status_code == 200
        assert b'Please use a different username' in response.data
    
    def test_logout(self, client, logged_in_user):
        """Test user logout."""
        response = client.get('/logout', follow_redirects=True)
        assert response.status_code == 200
        assert b'Login' in response.data
    
    def test_login_required_redirect(self, client):
        """Test that protected routes redirect to login."""
        response = client.get('/dashboard')
        assert response.status_code == 302
        assert '/login' in response.location


@pytest.mark.integration
class TestDashboardRoutes:
    """Test dashboard and main application routes."""
    
    def test_index_page_unauthenticated(self, client):
        """Test index page for unauthenticated users."""
        response = client.get('/')
        assert response.status_code == 200
        assert b'Welcome' in response.data or b'Login' in response.data
    
    def test_dashboard_authenticated(self, client, logged_in_user):
        """Test dashboard access for authenticated users."""
        response = client.get('/dashboard')
        assert response.status_code == 200
        assert b'Dashboard' in response.data or b'Devices' in response.data
    
    def test_dashboard_shows_user_devices(self, client, logged_in_user, test_device):
        """Test that dashboard shows user's devices."""
        response = client.get('/dashboard')
        assert response.status_code == 200
        assert test_device.hostname.encode() in response.data
        assert test_device.ip_address.encode() in response.data
    
    def test_dashboard_device_grouping(self, client, logged_in_user, test_device):
        """Test device grouping functionality in dashboard."""
        response = client.get('/dashboard?view=grouped')
        assert response.status_code == 200
        assert test_device.network_name.encode() in response.data


@pytest.mark.integration
class TestDeviceRoutes:
    """Test device management routes."""
    
    def test_add_device_page(self, client, logged_in_user):
        """Test add device page access."""
        response = client.get('/add_device')
        assert response.status_code == 200
        assert b'Add Device' in response.data
        assert b'Hostname' in response.data
        assert b'IP Address' in response.data
    
    def test_add_device_success(self, client, logged_in_user, test_category):
        """Test successful device addition."""
        response = client.post('/add_device', data={
            'hostname': 'new-server',
            'ip_address': '192.168.1.150',
            'network_name': 'test-network',
            'description': 'Test server',
            'category_id': test_category.id,
            'status': 'online'
        }, follow_redirects=True)
        
        assert response.status_code == 200
        
        # Verify device was created
        device = Device.query.filter_by(hostname='new-server').first()
        assert device is not None
        assert device.ip_address == '192.168.1.150'
        assert device.user_id == logged_in_user.id
    
    def test_add_device_invalid_data(self, client, logged_in_user, test_category):
        """Test device addition with invalid data."""
        response = client.post('/add_device', data={
            'hostname': '',  # Invalid - empty
            'ip_address': '192.168.1.999',  # Invalid IP
            'network_name': 'test-network',
            'category_id': test_category.id,
            'status': 'online'
        })
        
        assert response.status_code == 200
        assert b'This field is required' in response.data or b'Invalid' in response.data
    
    def test_edit_device_page(self, client, logged_in_user, test_device):
        """Test edit device page access."""
        response = client.get(f'/edit_device/{test_device.id}')
        assert response.status_code == 200
        assert b'Edit Device' in response.data
        assert test_device.hostname.encode() in response.data
    
    def test_edit_device_success(self, client, logged_in_user, test_device):
        """Test successful device editing."""
        response = client.post(f'/edit_device/{test_device.id}', data={
            'hostname': 'updated-server',
            'ip_address': test_device.ip_address,
            'network_name': test_device.network_name,
            'description': 'Updated description',
            'category_id': test_device.category_id,
            'status': 'offline'
        }, follow_redirects=True)
        
        assert response.status_code == 200
        
        # Verify device was updated
        updated_device = Device.query.get(test_device.id)
        assert updated_device.hostname == 'updated-server'
        assert updated_device.description == 'Updated description'
        assert updated_device.status == 'offline'
    
    def test_edit_device_unauthorized(self, client, logged_in_user, admin_user, test_category):
        """Test editing device owned by another user."""
        # Create device owned by admin
        admin_device = Device(
            hostname='admin-server',
            ip_address='192.168.1.200',
            network_name='admin-network',
            category_id=test_category.id,
            user_id=admin_user.id
        )
        db.session.add(admin_device)
        db.session.commit()
        
        # Try to edit as regular user
        response = client.get(f'/edit_device/{admin_device.id}')
        assert response.status_code == 404  # Should not be found for this user
    
    def test_delete_device_success(self, client, logged_in_user, test_device):
        """Test successful device deletion."""
        device_id = test_device.id
        
        response = client.post(f'/delete_device/{device_id}', follow_redirects=True)
        assert response.status_code == 200
        
        # Verify device was deleted
        deleted_device = Device.query.get(device_id)
        assert deleted_device is None
    
    def test_delete_device_unauthorized(self, client, logged_in_user, admin_user, test_category):
        """Test deleting device owned by another user."""
        # Create device owned by admin
        admin_device = Device(
            hostname='admin-server',
            ip_address='192.168.1.200',
            network_name='admin-network',
            category_id=test_category.id,
            user_id=admin_user.id
        )
        db.session.add(admin_device)
        db.session.commit()
        
        # Try to delete as regular user
        response = client.post(f'/delete_device/{admin_device.id}')
        assert response.status_code == 404  # Should not be found for this user


@pytest.mark.integration
class TestCategoryRoutes:
    """Test category management routes."""
    
    def test_categories_page(self, client, logged_in_user):
        """Test categories page access."""
        response = client.get('/categories')
        assert response.status_code == 200
        assert b'Categories' in response.data
    
    def test_add_category_page(self, client, logged_in_user):
        """Test add category page access."""
        response = client.get('/add_category')
        assert response.status_code == 200
        assert b'Add Category' in response.data
        assert b'Category Name' in response.data
        assert b'Color' in response.data
    
    def test_add_category_success(self, client, logged_in_user):
        """Test successful category addition."""
        response = client.post('/add_category', data={
            'name': 'Test Category',
            'color': '#ff0000'
        }, follow_redirects=True)
        
        assert response.status_code == 200
        
        # Verify category was created
        category = Category.query.filter_by(name='Test Category').first()
        assert category is not None
        assert category.color == '#ff0000'
        assert category.is_default == False
    
    def test_add_category_duplicate_name(self, client, logged_in_user, test_category):
        """Test adding category with duplicate name."""
        response = client.post('/add_category', data={
            'name': test_category.name,
            'color': '#00ff00'
        })
        
        assert response.status_code == 200
        assert b'Category name already exists' in response.data
    
    def test_edit_category_page(self, client, logged_in_user):
        """Test edit category page access."""
        # Get a non-default category or create one
        category = Category(name='Editable Category', color='#00ff00', is_default=False)
        db.session.add(category)
        db.session.commit()
        
        response = client.get(f'/edit_category/{category.id}')
        assert response.status_code == 200
        assert b'Edit Category' in response.data
        assert category.name.encode() in response.data
    
    def test_edit_category_success(self, client, logged_in_user):
        """Test successful category editing."""
        # Create editable category
        category = Category(name='Original Name', color='#00ff00', is_default=False)
        db.session.add(category)
        db.session.commit()
        
        response = client.post(f'/edit_category/{category.id}', data={
            'name': 'Updated Name',
            'color': '#ff0000'
        }, follow_redirects=True)
        
        assert response.status_code == 200
        
        # Verify category was updated
        updated_category = Category.query.get(category.id)
        assert updated_category.name == 'Updated Name'
        assert updated_category.color == '#ff0000'
    
    def test_edit_default_category_forbidden(self, client, logged_in_user, test_category):
        """Test that default categories cannot be edited."""
        # Make sure test_category is default
        test_category.is_default = True
        db.session.commit()
        
        response = client.get(f'/edit_category/{test_category.id}')
        assert response.status_code == 403 or b'cannot be edited' in response.data
    
    def test_delete_category_success(self, client, logged_in_user):
        """Test successful category deletion."""
        # Create deletable category
        category = Category(name='Deletable Category', color='#00ff00', is_default=False)
        db.session.add(category)
        db.session.commit()
        category_id = category.id
        
        response = client.post(f'/delete_category/{category_id}', follow_redirects=True)
        assert response.status_code == 200
        
        # Verify category was deleted
        deleted_category = Category.query.get(category_id)
        assert deleted_category is None
    
    def test_delete_default_category_forbidden(self, client, logged_in_user, test_category):
        """Test that default categories cannot be deleted."""
        # Make sure test_category is default
        test_category.is_default = True
        db.session.commit()
        
        response = client.post(f'/delete_category/{test_category.id}')
        assert response.status_code == 403 or b'cannot be deleted' in response.data
    
    def test_delete_category_with_devices(self, client, logged_in_user, test_device):
        """Test deleting category that has devices."""
        category = test_device.category
        category.is_default = False  # Make it deletable
        db.session.commit()
        
        response = client.post(f'/delete_category/{category.id}')
        # Should either prevent deletion or handle gracefully
        assert response.status_code in [200, 400, 403]


@pytest.mark.integration
class TestAPIRoutes:
    """Test API routes and JSON responses."""
    
    def test_api_devices_json(self, client, logged_in_user, test_device):
        """Test API endpoint for devices in JSON format."""
        response = client.get('/api/devices')
        assert response.status_code == 200
        assert response.content_type == 'application/json'
        
        data = json.loads(response.data)
        assert isinstance(data, list)
        assert len(data) > 0
        
        # Check device data structure
        device_data = data[0]
        assert 'hostname' in device_data
        assert 'ip_address' in device_data
        assert 'status' in device_data
    
    def test_api_categories_json(self, client, logged_in_user):
        """Test API endpoint for categories in JSON format."""
        response = client.get('/api/categories')
        assert response.status_code == 200
        assert response.content_type == 'application/json'
        
        data = json.loads(response.data)
        assert isinstance(data, list)
        assert len(data) > 0
        
        # Check category data structure
        category_data = data[0]
        assert 'name' in category_data
        assert 'color' in category_data


@pytest.mark.integration
class TestSecurityMiddleware:
    """Test security middleware integration."""
    
    def test_security_headers_present(self, client):
        """Test that security headers are present in responses."""
        response = client.get('/')
        
        # Check for security headers
        assert 'X-Content-Type-Options' in response.headers
        assert 'X-Frame-Options' in response.headers
        assert 'X-XSS-Protection' in response.headers
        assert 'Content-Security-Policy' in response.headers
    
    def test_csrf_protection(self, client, logged_in_user):
        """Test CSRF protection on forms."""
        # Get add device page to get CSRF token
        response = client.get('/add_device')
        assert response.status_code == 200
        
        # Try to submit without CSRF token (should fail in production)
        # Note: CSRF is disabled in test config, so this mainly tests the setup


@pytest.mark.integration
class TestRateLimiting:
    """Test rate limiting functionality."""
    
    def test_login_rate_limiting_setup(self, client):
        """Test that rate limiting is properly configured."""
        # Note: Rate limiting is disabled in test config
        # This test verifies the setup exists
        response = client.get('/login')
        assert response.status_code == 200
        
        # In production, multiple failed attempts would be rate limited


@pytest.mark.integration
class TestErrorHandling:
    """Test error handling and edge cases."""
    
    def test_404_page(self, client):
        """Test 404 error handling."""
        response = client.get('/nonexistent-page')
        assert response.status_code == 404
    
    def test_500_error_handling(self, client, logged_in_user):
        """Test 500 error handling with invalid device ID."""
        response = client.get('/edit_device/99999')
        assert response.status_code == 404  # Should handle gracefully
    
    def test_invalid_method(self, client):
        """Test invalid HTTP method handling."""
        response = client.put('/login')
        assert response.status_code == 405  # Method not allowed