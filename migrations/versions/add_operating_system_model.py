"""Add OperatingSystem model and migrate existing OS data

Revision ID: add_operating_system_model
Revises: performance_indexes_001
Create Date: 2025-12-04 18:45:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.sql import table, column


# revision identifiers, used by Alembic.
revision = 'add_operating_system_model'
down_revision = 'performance_indexes_001'
branch_labels = None
depends_on = None


def upgrade():
    # Create operating_system table
    op.create_table('operating_system',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('is_default', sa.Boolean(), nullable=True),
        sa.Column('user_id', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['user.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Create indexes for operating_system table (PostgreSQL compatible)
    op.create_index('ix_operating_system_user_id', 'operating_system', ['user_id'], unique=False)
    op.create_index('ix_operating_system_is_default', 'operating_system', ['is_default'], unique=False)
    op.create_index('ix_operating_system_name', 'operating_system', ['name'], unique=False)
    
    # Seed default operating systems
    operating_system_table = table('operating_system',
        column('name', sa.String),
        column('is_default', sa.Boolean),
        column('user_id', sa.Integer),
        column('created_at', sa.DateTime)
    )
    
    default_os_list = [
        'Windows Server 2022',
        'Windows Server 2019',
        'Windows Server 2016',
        'Windows 11',
        'Windows 10',
        'Ubuntu 24.04 LTS',
        'Ubuntu 22.04 LTS',
        'Ubuntu 20.04 LTS',
        'Ubuntu 18.04 LTS',
        'CentOS 9',
        'CentOS 8',
        'RHEL 9',
        'RHEL 8',
        'Debian 13',
        'Debian 12',
        'Debian 11',
        'Rocky Linux 9',
        'Rocky Linux 8',
        'AlmaLinux 9',
        'AlmaLinux 8',
        'SUSE Linux Enterprise 15',
        'openSUSE Leap 15',
        'macOS Sonoma',
        'macOS Ventura',
        'macOS Monterey',
        'FreeBSD 14',
        'FreeBSD 13',
        'VMware ESXi 8.0',
        'VMware ESXi 7.0',
        'Proxmox VE 8',
        'Proxmox VE 7',
        'Other'
    ]
    
    from datetime import datetime
    op.bulk_insert(operating_system_table, [
        {'name': os_name, 'is_default': True, 'user_id': None, 'created_at': datetime.utcnow()}
        for os_name in default_os_list
    ])
    
    # Add os_id foreign key column to device table (PostgreSQL compatible)
    op.add_column('device', sa.Column('os_id', sa.Integer(), nullable=True))
    op.create_foreign_key('fk_device_os_id', 'device', 'operating_system', ['os_id'], ['id'])
    op.create_index('ix_device_os_id', 'device', ['os_id'], unique=False)
    
    # Migrate existing operating_system string data to os_id references
    # This SQL will:
    # 1. Find matching OS in operating_system table by name
    # 2. Update device.os_id with the matched operating_system.id
    connection = op.get_bind()
    connection.execute(sa.text("""
        UPDATE device
        SET os_id = (
            SELECT id FROM operating_system
            WHERE operating_system.name = device.operating_system
            LIMIT 1
        )
        WHERE device.operating_system IS NOT NULL
        AND device.operating_system != ''
    """))


def downgrade():
    # Restore operating_system string data from os_id references
    connection = op.get_bind()
    connection.execute(sa.text("""
        UPDATE device
        SET operating_system = (
            SELECT name FROM operating_system
            WHERE operating_system.id = device.os_id
            LIMIT 1
        )
        WHERE device.os_id IS NOT NULL
    """))
    
    # Remove os_id column from device table (PostgreSQL compatible)
    op.drop_index('ix_device_os_id', table_name='device')
    op.drop_constraint('fk_device_os_id', 'device', type_='foreignkey')
    op.drop_column('device', 'os_id')
    
    # Drop operating_system table indexes and table (PostgreSQL compatible)
    op.drop_index('ix_operating_system_name', table_name='operating_system')
    op.drop_index('ix_operating_system_is_default', table_name='operating_system')
    op.drop_index('ix_operating_system_user_id', table_name='operating_system')
    
    op.drop_table('operating_system')
