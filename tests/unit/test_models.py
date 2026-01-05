"""
Unit tests for database models.
"""
import pytest
from datetime import datetime, timedelta
from app.models import User, Category, Device
from app import db
from werkzeug.security import check_password_hash


@pytest.mark.unit
@pytest.mark.database
class TestUserModel:
    """Test User model functionality."""
    
    def test_create_user(self, clean_db):
        """Test creating a new user."""
        user = User(
            username='newuser',
            email='newuser@example.com'
        )
        user.set_password('testpassword')
        
        db.session.add(user)
        db.session.commit()
        
        # Verify user was created
        saved_user = User.query.filter_by(username='newuser').first()
        assert saved_user is not None
        assert saved_user.email == 'newuser@example.com'
        assert saved_user.password_hash is not None
    
    def test_set_password(self, clean_db):
        """Test password hashing."""
        user = User(username='testuser', email='test@example.com')
        user.set_password('mypassword')
        
        assert user.password_hash is not None
        assert user.password_hash != 'mypassword'
        assert len(user.password_hash) > 20  # Bcrypt hash should be long
    
    def test_check_password(self, clean_db):
        """Test password verification."""
        user = User(username='testuser', email='test@example.com')
        user.set_password('correctpassword')
        
        assert user.check_password('correctpassword') == True
        assert user.check_password('wrongpassword') == False
        assert user.check_password('') == False
    
    def test_user_repr(self, test_user):
        """Test user string representation."""
        repr_str = repr(test_user)
        assert 'testuser' in repr_str
    
    def test_user_devices_relationship(self, test_user, test_category):
        """Test user-devices relationship."""
        # Create devices for user
        device1 = Device(
            hostname='server1',
            ip_address='192.168.1.10',
            network_name='home',
            category_id=test_category.id,
            user_id=test_user.id
        )
        device2 = Device(
            hostname='server2',
            ip_address='192.168.1.11',
            network_name='home',
            category_id=test_category.id,
            user_id=test_user.id
        )
        
        db.session.add_all([device1, device2])
        db.session.commit()
        
        # Test relationship
        assert len(test_user.devices) == 2
        assert device1 in test_user.devices
        assert device2 in test_user.devices
    
    def test_username_uniqueness(self, clean_db):
        """Test that usernames must be unique."""
        user1 = User(username='unique', email='user1@example.com')
        user1.set_password('password')
        db.session.add(user1)
        db.session.commit()
        
        # Try to create another user with same username
        user2 = User(username='unique', email='user2@example.com')
        user2.set_password('password')
        db.session.add(user2)
        
        with pytest.raises(Exception):  # Should raise integrity error
            db.session.commit()
    
    def test_email_uniqueness(self, clean_db):
        """Test that emails must be unique."""
        user1 = User(username='user1', email='same@example.com')
        user1.set_password('password')
        db.session.add(user1)
        db.session.commit()
        
        # Try to create another user with same email
        user2 = User(username='user2', email='same@example.com')
        user2.set_password('password')
        db.session.add(user2)
        
        with pytest.raises(Exception):  # Should raise integrity error
            db.session.commit()


@pytest.mark.unit
@pytest.mark.database
class TestCategoryModel:
    """Test Category model functionality."""
    
    def test_create_category(self, clean_db):
        """Test creating a new category."""
        category = Category(
            name='Test Category',
            color='#ff0000'
        )
        
        db.session.add(category)
        db.session.commit()
        
        # Verify category was created
        saved_category = Category.query.filter_by(name='Test Category').first()
        assert saved_category is not None
        assert saved_category.color == '#ff0000'
        assert saved_category.is_default == False
    
    def test_category_repr(self, test_category):
        """Test category string representation."""
        repr_str = repr(test_category)
        assert test_category.name in repr_str
    
    def test_category_devices_relationship(self, test_category, test_user):
        """Test category-devices relationship."""
        # Create devices in this category
        device1 = Device(
            hostname='server1',
            ip_address='192.168.1.10',
            network_name='home',
            category_id=test_category.id,
            user_id=test_user.id
        )
        device2 = Device(
            hostname='server2',
            ip_address='192.168.1.11',
            network_name='home',
            category_id=test_category.id,
            user_id=test_user.id
        )
        
        db.session.add_all([device1, device2])
        db.session.commit()
        
        # Test relationship
        assert len(test_category.devices) == 2
        assert device1 in test_category.devices
        assert device2 in test_category.devices
    
    def test_default_categories_exist(self, app_context):
        """Test that default categories are created."""
        default_names = ['Server', 'Network Equipment', 'Storage', 'Security', 
                        'IoT Device', 'Workstation', 'Other']
        
        for name in default_names:
            category = Category.query.filter_by(name=name).first()
            assert category is not None
            assert category.color is not None
            assert len(category.color) == 7  # #RRGGBB format
    
    def test_category_name_uniqueness(self, clean_db):
        """Test that category names must be unique."""
        category1 = Category(name='Unique Category', color='#ff0000')
        db.session.add(category1)
        db.session.commit()
        
        # Try to create another category with same name
        category2 = Category(name='Unique Category', color='#00ff00')
        db.session.add(category2)
        
        with pytest.raises(Exception):  # Should raise integrity error
            db.session.commit()


@pytest.mark.unit
@pytest.mark.database
class TestDeviceModel:
    """Test Device model functionality."""
    
    def test_create_device(self, test_user, test_category):
        """Test creating a new device."""
        device = Device(
            hostname='test-device',
            ip_address='192.168.1.50',
            network_name='test-network',
            notes='Test device notes',
            category_id=test_category.id,
            user_id=test_user.id,
            status='online'
        )
        
        db.session.add(device)
        db.session.commit()
        
        # Verify device was created
        saved_device = Device.query.filter_by(hostname='test-device').first()
        assert saved_device is not None
        assert saved_device.ip_address == '192.168.1.50'
        assert saved_device.network_name == 'test-network'
        assert saved_device.notes == 'Test device notes'
        assert saved_device.status == 'online'
        assert saved_device.category_id == test_category.id
        assert saved_device.user_id == test_user.id
    
    def test_device_repr(self, test_device):
        """Test device string representation."""
        repr_str = repr(test_device)
        assert test_device.hostname in repr_str
        assert 'Device' in repr_str
    
    def test_device_relationships(self, test_device, test_user, test_category):
        """Test device relationships with user and category."""
        assert test_device.owner == test_user
        assert test_device.category == test_category
        assert test_device.owner.username == test_user.username
        assert test_device.category.name == test_category.name
    
    def test_device_timestamps(self, test_user, test_category):
        """Test device timestamp fields."""
        device = Device(
            hostname='timestamp-test',
            ip_address='192.168.1.60',
            network_name='test',
            category_id=test_category.id,
            user_id=test_user.id
        )
        
        # Before saving
        assert device.created_at is None
        assert device.updated_at is None
        
        db.session.add(device)
        db.session.commit()
        
        # After saving
        assert device.created_at is not None
        assert device.updated_at is not None
        assert isinstance(device.created_at, datetime)
        assert isinstance(device.updated_at, datetime)
        
        # Test that timestamps are recent
        now = datetime.utcnow()
        assert (now - device.created_at).total_seconds() < 5
        assert (now - device.updated_at).total_seconds() < 5
    
    def test_device_last_seen_update(self, test_device):
        """Test updating last_seen timestamp."""
        original_last_seen = test_device.last_seen
        
        # Update status to online (should update last_seen)
        test_device.status = 'online'
        test_device.last_seen = datetime.utcnow()
        db.session.commit()
        
        assert test_device.last_seen > original_last_seen if original_last_seen else True
    
    def test_device_status_values(self, test_user, test_category):
        """Test device status field values."""
        valid_statuses = ['online', 'offline', 'unknown']
        
        for status in valid_statuses:
            device = Device(
                hostname=f'device-{status}',
                ip_address=f'192.168.1.{hash(status) % 100 + 100}',
                network_name='test',
                category_id=test_category.id,
                user_id=test_user.id,
                status=status
            )
            db.session.add(device)
        
        db.session.commit()
        
        # Verify all devices were created with correct status
        for status in valid_statuses:
            device = Device.query.filter_by(hostname=f'device-{status}').first()
            assert device is not None
            assert device.status == status
    
    def test_device_hostname_ip_uniqueness_per_user(self, test_user, admin_user, test_category):
        """Test that hostname+IP combinations must be unique per user."""
        # Same user cannot have devices with same hostname+IP
        device1 = Device(
            hostname='duplicate',
            ip_address='192.168.1.100',
            network_name='network1',
            category_id=test_category.id,
            user_id=test_user.id
        )
        db.session.add(device1)
        db.session.commit()
        
        device2 = Device(
            hostname='duplicate',
            ip_address='192.168.1.100',
            network_name='network2',  # Different network
            category_id=test_category.id,
            user_id=test_user.id
        )
        db.session.add(device2)
        
        with pytest.raises(Exception):  # Should raise integrity error
            db.session.commit()
        
        # But different users can have same hostname+IP
        db.session.rollback()
        device3 = Device(
            hostname='duplicate',
            ip_address='192.168.1.100',
            network_name='network1',
            category_id=test_category.id,
            user_id=admin_user.id  # Different user
        )
        db.session.add(device3)
        db.session.commit()  # Should succeed
    
    def test_device_cascade_delete_user(self, test_device, test_user):
        """Test that devices are deleted when user is deleted."""
        user_id = test_user.id
        device_id = test_device.id
        
        # Delete user
        db.session.delete(test_user)
        db.session.commit()
        
        # Device should be deleted too
        deleted_device = Device.query.get(device_id)
        assert deleted_device is None
    
    def test_device_category_relationship_constraint(self, test_device, test_category):
        """Test that devices require valid category."""
        # Device should be linked to category
        assert test_device.category == test_category
        
        # Deleting category should handle constraint properly
        category_id = test_category.id
        db.session.delete(test_category)
        
        # This might raise an error or set category_id to NULL depending on constraint
        with pytest.raises(Exception):
            db.session.commit()