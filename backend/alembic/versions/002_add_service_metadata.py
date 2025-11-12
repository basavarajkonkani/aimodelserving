"""add service metadata to model_versions

Revision ID: 002
Revises: 001
Create Date: 2025-11-11 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '002'
down_revision = '001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add service metadata columns to model_versions table
    op.add_column('model_versions', sa.Column('service_port', sa.Integer(), nullable=True))
    op.add_column('model_versions', sa.Column('service_pid', sa.Integer(), nullable=True))
    op.add_column('model_versions', sa.Column('service_status', sa.String(length=20), nullable=True))
    op.add_column('model_versions', sa.Column('service_url', sa.Text(), nullable=True))


def downgrade() -> None:
    # Remove service metadata columns
    op.drop_column('model_versions', 'service_url')
    op.drop_column('model_versions', 'service_status')
    op.drop_column('model_versions', 'service_pid')
    op.drop_column('model_versions', 'service_port')
