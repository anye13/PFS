"""add password reset codes table

Revision ID: add_password_reset_table
Revises: 
Create Date: 2024-03-15

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'add_password_reset_table'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 创建密码重置验证码表
    op.create_table(
        'password_reset_codes',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('code', sa.String(length=6), nullable=False),
        sa.Column('expires_at', sa.DateTime(), nullable=False),
        sa.Column('is_used', sa.Boolean(), nullable=True, default=False),
        sa.Column('created_at', sa.DateTime(), nullable=True, default=sa.func.now()),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id')
    )
    
    # 创建索引
    op.create_index('ix_password_reset_codes_id', 'password_reset_codes', ['id'], unique=False)
    op.create_index('ix_password_reset_codes_user_id', 'password_reset_codes', ['user_id'], unique=False)


def downgrade() -> None:
    # 删除表和索引
    op.drop_index('ix_password_reset_codes_user_id', table_name='password_reset_codes')
    op.drop_index('ix_password_reset_codes_id', table_name='password_reset_codes')
    op.drop_table('password_reset_codes')
