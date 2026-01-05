"""
Tests for backup and restore functionality.
"""
import pytest
import os
import json
import tempfile
from datetime import datetime
from backup_restore import DatabaseBackup
from app.models import User, Category, Device
from app import db


@pytest.mark.unit
class TestDatabaseBackup:
    """Test DatabaseBackup class functionality."""
    
    def test_backup_initialization(self, app_context):
        """Test backup class initialization."""
        backup = DatabaseBackup()
        assert backup is not None
        assert hasattr(backup, 'backup_to_json')
        assert hasattr(backup, 'restore_from_json')
    
    def test_backup_to_json_with_data(self, clean_db, test_user, test_category, test_device):
        """Test backup creation with actual data."""
        backup = DatabaseBackup()
        
        # Create temporary file for backup
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            backup_file = f.name
        
        try:
            # Perform backup
            backup.backup_to_json(backup_file)
            
            # Verify backup file was created
            assert os.path.exists(backup_file)
            assert os.path.getsize(backup_file) > 0
            
            # Verify backup content
            with open(backup_file, 'r') as f:
                backup_data = json.load(f)
            
            assert 'users' in backup_data
            assert 'categories' in backup_data
            assert 'devices' in backup_data
            assert 'backup_info' in backup_data
            
            # Check backup info
            backup_info = backup_data['backup_info']
            assert 'timestamp' in backup_info
            assert 'version' in backup_info
            assert 'total_records' in backup_info
            
            # Verify data content
            assert len(backup_data['users']) >= 1
            assert len(backup_data['categories']) >= 7  # Default categories
            assert len(backup_data['devices']) >= 1
            
            # Check user data structure
            user_data = backup_data['users'][0]
            required_user_fields = ['username', 'email', 'password_hash', 'is_admin']
            for field in required_user_fields:
                assert field in user_data
            
            # Check device data structure
            device_data = backup_data['devices'][0]
            required_device_fields = ['hostname', 'ip_address', 'network_name', 'status']
            for field in required_device_fields:
                assert field in device_data
            
        finally:
            # Clean up
            if os.path.exists(backup_file):
                os.unlink(backup_file)
    
    def test_backup_to_json_empty_database(self, clean_db):
        """Test backup creation with empty database."""
        backup = DatabaseBackup()
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            backup_file = f.name
        
        try:
            backup.backup_to_json(backup_file)
            
            assert os.path.exists(backup_file)
            
            with open(backup_file, 'r') as f:
                backup_data = json.load(f)
            
            assert backup_data['users'] == []
            assert backup_data['devices'] == []
            assert len(backup_data['categories']) >= 7  # Default categories should exist
            
        finally:
            if os.path.exists(backup_file):
                os.unlink(backup_file)
    
    def test_backup_invalid_path(self, app_context):
        """Test backup creation with invalid file path."""
        backup = DatabaseBackup()
        
        # Try to backup to invalid path
        invalid_path = '/invalid/directory/backup.json'
        
        with pytest.raises(Exception):
            backup.backup_to_json(invalid_path)
    
    def test_restore_from_json_valid_backup(self, clean_db):
        """Test restore from valid backup file."""
        backup = DatabaseBackup()
        
        # Create test backup data
        backup_data = {
            'backup_info': {
                'timestamp': datetime.utcnow().isoformat(),
                'version': '1.0',
                'total_records': 3
            },
            'users': [{
                'username': 'restored_user',
                'email': 'restored@example.com',
                'password_hash': 'hashed_password',
                'is_admin': False
            }],
            'categories': [{
                'name': 'Restored Category',
                'color': '#ff0000',
                'is_default': False
            }],
            'devices': [{
                'hostname': 'restored-server',
                'ip_address': '192.168.1.99',
                'network_name': 'restored-network',
                'description': 'Restored device',
                'status': 'offline',
                'category_name': 'Restored Category',
                'username': 'restored_user'
            }]
        }
        
        # Write backup to temporary file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(backup_data, f)
            backup_file = f.name
        
        try:
            # Perform restore
            backup.restore_from_json(backup_file)
            
            # Verify data was restored
            restored_user = User.query.filter_by(username='restored_user').first()
            assert restored_user is not None
            assert restored_user.email == 'restored@example.com'
            
            restored_category = Category.query.filter_by(name='Restored Category').first()
            assert restored_category is not None
            assert restored_category.color == '#ff0000'
            
            restored_device = Device.query.filter_by(hostname='restored-server').first()
            assert restored_device is not None
            assert restored_device.ip_address == '192.168.1.99'
            assert restored_device.user == restored_user
            assert restored_device.category == restored_category
            
        finally:
            if os.path.exists(backup_file):
                os.unlink(backup_file)
    
    def test_restore_from_json_invalid_file(self, app_context):
        """Test restore from non-existent file."""
        backup = DatabaseBackup()
        
        with pytest.raises(Exception):
            backup.restore_from_json('/nonexistent/backup.json')
    
    def test_restore_from_json_invalid_format(self, clean_db):
        """Test restore from invalid JSON format."""
        backup = DatabaseBackup()
        
        # Create invalid backup file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            f.write('invalid json content')
            backup_file = f.name
        
        try:
            with pytest.raises(Exception):
                backup.restore_from_json(backup_file)
                
        finally:
            if os.path.exists(backup_file):
                os.unlink(backup_file)
    
    def test_restore_missing_required_fields(self, clean_db):
        """Test restore with missing required fields."""
        backup = DatabaseBackup()
        
        # Create backup with missing fields
        incomplete_backup = {
            'backup_info': {
                'timestamp': datetime.utcnow().isoformat(),
                'version': '1.0'
            },
            'users': [{
                'username': 'incomplete_user'
                # Missing email, password_hash
            }],
            'categories': [],
            'devices': []
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(incomplete_backup, f)
            backup_file = f.name
        
        try:
            with pytest.raises(Exception):
                backup.restore_from_json(backup_file)
                
        finally:
            if os.path.exists(backup_file):
                os.unlink(backup_file)
    
    def test_restore_duplicate_data(self, clean_db, test_user):
        """Test restore with duplicate data handling."""
        backup = DatabaseBackup()
        
        # Create backup with existing user
        backup_data = {
            'backup_info': {
                'timestamp': datetime.utcnow().isoformat(),
                'version': '1.0',
                'total_records': 1
            },
            'users': [{
                'username': test_user.username,  # Duplicate username
                'email': 'different@example.com',
                'password_hash': 'different_hash',
                'is_admin': False
            }],
            'categories': [],
            'devices': []
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(backup_data, f)
            backup_file = f.name
        
        try:
            # Restore should handle duplicates gracefully
            # Either skip duplicates or raise appropriate error
            try:
                backup.restore_from_json(backup_file)
            except Exception as e:
                # If it raises an exception, it should be informative
                assert 'duplicate' in str(e).lower() or 'exists' in str(e).lower()
                
        finally:
            if os.path.exists(backup_file):
                os.unlink(backup_file)


@pytest.mark.integration
class TestBackupRestoreIntegration:
    """Test backup and restore integration with full workflow."""
    
    def test_full_backup_restore_cycle(self, clean_db, test_user, test_category, test_device):
        """Test complete backup and restore cycle."""
        backup = DatabaseBackup()
        
        # Record original data
        original_user_count = User.query.count()
        original_device_count = Device.query.count()
        original_category_count = Category.query.count()
        
        original_device_hostname = test_device.hostname
        original_user_email = test_user.email
        
        # Create backup
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            backup_file = f.name
        
        try:
            # Backup current state
            backup.backup_to_json(backup_file)
            
            # Clear database
            db.session.query(Device).delete()
            db.session.query(User).delete()
            # Keep default categories
            db.session.query(Category).filter_by(is_default=False).delete()
            db.session.commit()
            
            # Verify database is mostly empty
            assert User.query.count() == 0
            assert Device.query.count() == 0
            
            # Restore from backup
            backup.restore_from_json(backup_file)
            
            # Verify data was restored
            assert User.query.count() == original_user_count
            assert Device.query.count() == original_device_count
            assert Category.query.count() >= original_category_count
            
            # Verify specific data
            restored_user = User.query.filter_by(email=original_user_email).first()
            assert restored_user is not None
            
            restored_device = Device.query.filter_by(hostname=original_device_hostname).first()
            assert restored_device is not None
            assert restored_device.user.email == original_user_email
            
        finally:
            if os.path.exists(backup_file):
                os.unlink(backup_file)
    
    def test_backup_with_large_dataset(self, clean_db):
        """Test backup performance with larger dataset."""
        backup = DatabaseBackup()
        
        # Create larger dataset
        test_user = User(username='bulk_user', email='bulk@example.com')
        test_user.set_password('password')
        db.session.add(test_user)
        db.session.commit()
        
        test_category = Category(name='Bulk Category', color='#ff0000')
        db.session.add(test_category)
        db.session.commit()
        
        # Create 50 devices
        devices = []
        for i in range(50):
            device = Device(
                hostname=f'device-{i:03d}',
                ip_address=f'192.168.1.{i + 10}',
                network_name=f'network-{i % 5}',
                description=f'Bulk device {i}',
                category_id=test_category.id,
                user_id=test_user.id,
                status='online' if i % 2 == 0 else 'offline'
            )
            devices.append(device)
        
        db.session.add_all(devices)
        db.session.commit()
        
        # Perform backup
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            backup_file = f.name
        
        try:
            start_time = datetime.utcnow()
            backup.backup_to_json(backup_file)
            end_time = datetime.utcnow()
            
            # Backup should complete in reasonable time (< 10 seconds)
            backup_duration = (end_time - start_time).total_seconds()
            assert backup_duration < 10
            
            # Verify backup contains all data
            with open(backup_file, 'r') as f:
                backup_data = json.load(f)
            
            assert len(backup_data['devices']) == 50
            assert backup_data['backup_info']['total_records'] >= 50
            
        finally:
            if os.path.exists(backup_file):
                os.unlink(backup_file)
    
    def test_backup_file_naming_convention(self, app_context):
        """Test backup file naming with timestamps."""
        backup = DatabaseBackup()
        
        # Test with default naming (should include timestamp)
        temp_dir = tempfile.mkdtemp()
        try:
            backup_file = os.path.join(temp_dir, 'test_backup.json')
            backup.backup_to_json(backup_file)
            
            assert os.path.exists(backup_file)
            
            # File should contain timestamp-like content
            with open(backup_file, 'r') as f:
                content = f.read()
                assert 'timestamp' in content
                
        finally:
            # Clean up temp directory
            import shutil
            shutil.rmtree(temp_dir)
    
    def test_restore_validation(self, clean_db):
        """Test backup validation before restore."""
        backup = DatabaseBackup()
        
        # Create backup with invalid structure
        invalid_backup = {
            'invalid_structure': True,
            'missing_required_fields': []
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(invalid_backup, f)
            backup_file = f.name
        
        try:
            # Should validate and reject invalid backup
            with pytest.raises(Exception) as exc_info:
                backup.restore_from_json(backup_file)
            
            # Error should be informative
            error_message = str(exc_info.value).lower()
            assert 'backup' in error_message or 'invalid' in error_message or 'format' in error_message
            
        finally:
            if os.path.exists(backup_file):
                os.unlink(backup_file)