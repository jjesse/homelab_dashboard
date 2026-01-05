"""add device_type field for topology visualization

Revision ID: add_device_type_001
Revises: add_operating_system_model
Create Date: 2025-12-19 08:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'add_device_type_001'
down_revision = 'add_operating_system_model'
branch_labels = None
depends_on = None


def upgrade():
    # Add device_type column with default value 'physical'
    op.add_column('device', sa.Column('device_type', sa.String(length=20), nullable=True))
    
    # Update existing records to have 'physical' as default
    # For devices with a hypervisor set, change to 'virtual'
    op.execute("UPDATE device SET device_type = 'physical' WHERE device_type IS NULL")
    op.execute("UPDATE device SET device_type = 'virtual' WHERE hypervisor IS NOT NULL AND hypervisor != ''")
    
    # Make the column non-nullable after setting default values
    with op.batch_alter_table('device') as batch_op:
        batch_op.alter_column('device_type', nullable=False, server_default='physical')


def downgrade():
    # Remove device_type column
    op.drop_column('device', 'device_type')
