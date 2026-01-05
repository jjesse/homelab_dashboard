"""
Unit tests for security functions and middleware.
"""
import pytest
from app.security import (
    sanitize_html, validate_hostname, validate_ip_address,
    validate_network_name, validate_category_name,
    check_sql_injection_patterns, sanitize_form_data
)
from app.security_middleware import add_security_headers, check_session_security
from flask import Flask, session, request
from datetime import datetime, timedelta


class TestInputSanitization:
    """Test HTML sanitization functions."""
    
    def test_sanitize_html_removes_dangerous_tags(self):
        """Test that dangerous HTML tags are removed."""
        dangerous_html = '<script>alert("XSS")</script><div>Safe content</div>'
        result = sanitize_html(dangerous_html)
        assert '<script>' not in result
        assert 'alert("XSS")' not in result
        assert '<div>Safe content</div>' in result
    
    def test_sanitize_html_preserves_safe_tags(self):
        """Test that safe HTML tags are preserved."""
        safe_html = '<p>This is <strong>bold</strong> and <em>italic</em></p>'
        result = sanitize_html(safe_html)
        assert result == safe_html
    
    def test_sanitize_html_removes_javascript_attributes(self):
        """Test that JavaScript event attributes are removed."""
        dangerous_html = '<img src="image.jpg" onload="alert(\'XSS\')" alt="test">'
        result = sanitize_html(dangerous_html)
        assert 'onload' not in result
        assert 'alert' not in result
        assert 'src="image.jpg"' in result
        assert 'alt="test"' in result
    
    def test_sanitize_html_handles_empty_input(self):
        """Test sanitization with empty or None input."""
        assert sanitize_html('') == ''
        assert sanitize_html(None) == ''
    
    def test_sanitize_html_handles_non_string_input(self):
        """Test sanitization with non-string input."""
        assert sanitize_html(123) == '123'
        assert sanitize_html(['list']) == "['list']"


class TestValidationFunctions:
    """Test input validation functions."""
    
    def test_validate_hostname_valid_inputs(self):
        """Test hostname validation with valid inputs."""
        valid_hostnames = [
            'server01',
            'web-server',
            'db.example.com',
            'node-001.cluster.local',
            'server01.example.org'
        ]
        for hostname in valid_hostnames:
            is_valid, result = validate_hostname(hostname)
            assert is_valid == True
            assert result == hostname
    
    def test_validate_hostname_invalid_inputs(self):
        """Test hostname validation with invalid inputs."""
        invalid_hostnames = [
            '',
            'server_with_underscore',
            'server with spaces',
            'server@domain',
            'a' * 64,  # Too long label
            '.invalid.start',
            'invalid.end.',
            'server..double.dot'
        ]
        for hostname in invalid_hostnames:
            is_valid, error_msg = validate_hostname(hostname)
            assert is_valid == False
            assert isinstance(error_msg, str)
    
    def test_validate_ip_address_valid_ipv4(self):
        """Test IP validation with valid IPv4 addresses."""
        valid_ips = [
            '192.168.1.1',
            '10.0.0.1',
            '172.16.0.1',
            '127.0.0.1',
            '255.255.255.255'
        ]
        for ip in valid_ips:
            is_valid, result = validate_ip_address(ip)
            assert is_valid == True
            assert result == ip
    
    def test_validate_ip_address_valid_ipv6(self):
        """Test IP validation with valid IPv6 addresses."""
        valid_ips = [
            '::1',
            '2001:db8::1',
            'fe80::1',
            '2001:0db8:85a3:0000:0000:8a2e:0370:7334'
        ]
        for ip in valid_ips:
            is_valid, result = validate_ip_address(ip)
            assert is_valid == True
            assert result == ip
    
    def test_validate_ip_address_invalid_inputs(self):
        """Test IP validation with invalid inputs."""
        invalid_ips = [
            '',
            '192.168.1',
            '192.168.1.256',
            '192.168.1.1.1',
            'not.an.ip',
            '999.999.999.999'
        ]
        for ip in invalid_ips:
            is_valid, error_msg = validate_ip_address(ip)
            assert is_valid == False
            assert isinstance(error_msg, str)
    
    def test_validate_network_name_valid_inputs(self):
        """Test network name validation with valid inputs."""
        valid_names = [
            'home-network',
            'office_wifi',
            'DMZ-01',
            'guest.network',
            'production-env-01'
        ]
        for name in valid_names:
            is_valid, result = validate_network_name(name)
            assert is_valid == True
            assert result == name
    
    def test_validate_network_name_invalid_inputs(self):
        """Test network name validation with invalid inputs."""
        invalid_names = [
            'net@work',
            'net#work', 
            'a' * 101,  # Too long (>100 chars)
            'net$work',
            'net%work'
        ]
        for name in invalid_names:
            is_valid, error_msg = validate_network_name(name)
            assert is_valid == False
            assert isinstance(error_msg, str)
    
    def test_validate_network_name_empty_is_valid(self):
        """Test that empty network name is valid (optional field)."""
        is_valid, result = validate_network_name('')
        assert is_valid == True
        assert result == ''
    
    def test_validate_category_name_valid_inputs(self):
        """Test category name validation with valid inputs."""
        valid_names = [
            'Server',
            'Network Equipment',
            'IoT Device',
            'Storage-01',
            'Security_Camera'
        ]
        for name in valid_names:
            is_valid, result = validate_category_name(name)
            assert is_valid == True
            assert result == name
    
    def test_validate_category_name_invalid_inputs(self):
        """Test category name validation with invalid inputs."""
        invalid_names = [
            '',
            'a' * 51,  # Too long
            'cat@gory',
            'cat#gory',
            '<script>',
            'cat$gory'  # Invalid character
        ]
        for name in invalid_names:
            is_valid, error_msg = validate_category_name(name)
            assert is_valid == False
            assert isinstance(error_msg, str)


class TestSQLInjectionDetection:
    """Test SQL injection pattern detection."""
    
    def test_check_sql_injection_common_patterns(self):
        """Test detection of common SQL injection patterns returns False (unsafe)."""
        malicious_inputs = [
            "'; DROP TABLE users; --",
            "' OR 1=1 --",
            "admin' OR '1'='1",
            "' UNION SELECT * FROM users --",
            "'; DELETE FROM devices; --",
            "' OR 1=1#",
            "1' OR 1=1 LIMIT 1 -- '"
        ]
        for malicious_input in malicious_inputs:
            assert check_sql_injection_patterns(malicious_input) == False  # False = unsafe/detected
    
    def test_check_sql_injection_safe_inputs(self):
        """Test that safe inputs return True (safe)."""
        safe_inputs = [
            "server01",
            "192.168.1.1",
            "home-network",
            "This is a normal description",
            "user@example.com",
            "Password123!"
        ]
        for safe_input in safe_inputs:
            assert check_sql_injection_patterns(safe_input) == True  # True = safe
    
    def test_check_sql_injection_edge_cases(self):
        """Test edge cases for SQL injection detection."""
        edge_cases = [
            '',  # Empty string
            None,  # None value
            'SELECT',  # Single keyword (might be legitimate)
            'or',  # Common word that might appear normally
        ]
        for case in edge_cases:
            # Should not raise exceptions
            result = check_sql_injection_patterns(case)
            assert isinstance(result, bool)


class TestFormDataSanitization:
    """Test form data sanitization."""
    
    def test_sanitize_form_data_dict(self):
        """Test sanitization of form data dictionary."""
        form_data = {
            'hostname': '<script>alert("xss")</script>server01',
            'description': 'Normal description',
            'network': 'office<img onerror=alert(1) src=x>'
        }
        
        sanitized = sanitize_form_data(form_data)
        
        assert '<script>' not in sanitized['hostname']
        assert 'server01' in sanitized['hostname']
        assert sanitized['description'] == 'Normal description'
        assert 'onerror' not in sanitized['network']
        assert 'office' in sanitized['network']
    
    def test_sanitize_form_data_with_malicious_content(self):
        """Test sanitization removes malicious content from form data."""
        form_data = {
            'field1': '<script>alert("XSS")</script>Clean text',
            'field2': 'SELECT * FROM users; DROP TABLE devices;'
        }
        
        # This should raise an abort due to SQL injection
        with pytest.raises(Exception):  # Expecting abort(400)
            sanitize_form_data(form_data)
    
    def test_sanitize_form_data_empty_input(self):
        """Test sanitization with empty input."""
        assert sanitize_form_data({}) == {}


@pytest.mark.unit
class TestSecurityMiddleware:
    """Test security middleware functions."""
    
    def test_add_security_headers(self, app_context):
        """Test that security headers are added correctly."""
        app = app_context
        
        with app.test_request_context():
            response = app.response_class()
            add_security_headers(response)
            
            # Check that all security headers are present
            headers = dict(response.headers)
            
            assert 'X-Content-Type-Options' in headers
            assert headers['X-Content-Type-Options'] == 'nosniff'
            
            assert 'X-Frame-Options' in headers
            assert headers['X-Frame-Options'] == 'DENY'
            
            assert 'X-XSS-Protection' in headers
            assert headers['X-XSS-Protection'] == '1; mode=block'
            
            assert 'Strict-Transport-Security' in headers
            assert 'max-age=31536000' in headers['Strict-Transport-Security']
            
            assert 'Content-Security-Policy' in headers
            csp = headers['Content-Security-Policy']
            assert "'self'" in csp
            assert "'unsafe-inline'" in csp  # Needed for inline styles
    
    def test_check_session_security_fresh_session(self, app_context):
        """Test session security check with fresh session."""
        app = app_context
        
        with app.test_request_context():
            session['user_id'] = 1
            session['login_time'] = datetime.utcnow()
            
            # Fresh session should be valid
            assert check_session_security() == True
    
    def test_check_session_security_expired_session(self, app_context):
        """Test session security check with expired session."""
        app = app_context
        
        with app.test_request_context():
            session['user_id'] = 1
            # Set login time to 31 minutes ago (expired)
            session['login_time'] = datetime.utcnow() - timedelta(minutes=31)
            
            # Expired session should be invalid
            assert check_session_security() == False
    
    def test_check_session_security_no_session(self, app_context):
        """Test session security check with no active session."""
        app = app_context
        
        with app.test_request_context():
            # No session data
            assert check_session_security() == True  # No session is valid
    
    def test_check_session_security_malformed_session(self, app_context):
        """Test session security check with malformed session data."""
        app = app_context
        
        with app.test_request_context():
            session['user_id'] = 1
            # Invalid login_time format
            session['login_time'] = 'invalid-datetime'
            
            # Should handle gracefully and return False
            assert check_session_security() == False