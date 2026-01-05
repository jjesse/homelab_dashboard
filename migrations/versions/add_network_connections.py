"""add network connections table

Revision ID: add_network_connections
Revises: add_device_type_001
Create Date: 2025-12-19 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from datetime import datetime


# revision identifiers, used by Alembic.
revision = 'add_network_connections'
down_revision = 'add_device_type_001'
branch_labels = None
depends_on = None


def upgrade():
    # Create network_connections table
    op.create_table('network_connections',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('source_network', sa.String(length=100), nullable=False),
        sa.Column('target_network', sa.String(length=100), nullable=False),
        sa.Column('description', sa.String(length=255), nullable=True),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['user.id'], ),
        sa.PrimaryKeyConstraint('id')
    )


def downgrade():
    op.drop_table('network_connections')
