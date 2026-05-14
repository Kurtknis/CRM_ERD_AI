"""enterprise analytics summaries

Revision ID: 8a1b2c3d4e5f
Revises: 7def6781236a
Create Date: 2026-05-14 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = '8a1b2c3d4e5f'
down_revision = '7def6781236a'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'daily_sales_summary',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('summary_date', sa.Date(), nullable=False),
        sa.Column('branch_id', sa.Integer(), nullable=True),
        sa.Column('revenue', sa.Numeric(precision=15, scale=2), nullable=True),
        sa.Column('gross_profit', sa.Numeric(precision=15, scale=2), nullable=True),
        sa.Column('cogs', sa.Numeric(precision=15, scale=2), nullable=True),
        sa.Column('tax_amount', sa.Numeric(precision=15, scale=2), nullable=True),
        sa.Column('discount_amount', sa.Numeric(precision=15, scale=2), nullable=True),
        sa.Column('order_count', sa.Integer(), nullable=True),
        sa.Column('item_count', sa.Integer(), nullable=True),
        sa.Column('average_order_value', sa.Numeric(precision=15, scale=2), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['branch_id'], ['branches.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('summary_date', 'branch_id', name='uq_daily_sales_summary_date_branch'),
    )
    op.create_index('ix_daily_sales_summary_date_branch', 'daily_sales_summary', ['summary_date', 'branch_id'])
    op.create_index(op.f('ix_daily_sales_summary_branch_id'), 'daily_sales_summary', ['branch_id'])

    op.create_table(
        'monthly_finance_summary',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('year', sa.Integer(), nullable=False),
        sa.Column('month', sa.Integer(), nullable=False),
        sa.Column('branch_id', sa.Integer(), nullable=True),
        sa.Column('revenue', sa.Numeric(precision=15, scale=2), nullable=True),
        sa.Column('expenses', sa.Numeric(precision=15, scale=2), nullable=True),
        sa.Column('gross_profit', sa.Numeric(precision=15, scale=2), nullable=True),
        sa.Column('net_profit', sa.Numeric(precision=15, scale=2), nullable=True),
        sa.Column('transaction_count', sa.Integer(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['branch_id'], ['branches.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('year', 'month', 'branch_id', name='uq_monthly_finance_summary_period_branch'),
    )
    op.create_index('ix_monthly_finance_summary_period_branch', 'monthly_finance_summary', ['year', 'month', 'branch_id'])
    op.create_index(op.f('ix_monthly_finance_summary_branch_id'), 'monthly_finance_summary', ['branch_id'])

    op.create_table(
        'product_performance_summary',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('product_id', sa.Integer(), nullable=False),
        sa.Column('period_start', sa.Date(), nullable=False),
        sa.Column('period_type', sa.String(length=20), nullable=False),
        sa.Column('quantity_sold', sa.Integer(), nullable=True),
        sa.Column('revenue', sa.Numeric(precision=15, scale=2), nullable=True),
        sa.Column('cogs', sa.Numeric(precision=15, scale=2), nullable=True),
        sa.Column('gross_profit', sa.Numeric(precision=15, scale=2), nullable=True),
        sa.Column('current_stock', sa.Integer(), nullable=True),
        sa.Column('inventory_value', sa.Numeric(precision=15, scale=2), nullable=True),
        sa.Column('days_since_last_sale', sa.Integer(), nullable=True),
        sa.Column('daily_burn_rate', sa.Numeric(precision=12, scale=4), nullable=True),
        sa.Column('velocity_class', sa.String(length=20), nullable=True),
        sa.Column('suggested_reorder_days', sa.Integer(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['product_id'], ['products.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('product_id', 'period_start', 'period_type', name='uq_product_performance_period'),
    )
    op.create_index('ix_product_performance_product_period', 'product_performance_summary', ['product_id', 'period_start'])
    op.create_index('ix_product_performance_velocity', 'product_performance_summary', ['velocity_class'])

    op.create_table(
        'category_performance_summary',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('category', sa.String(length=50), nullable=False),
        sa.Column('period_start', sa.Date(), nullable=False),
        sa.Column('period_type', sa.String(length=20), nullable=False),
        sa.Column('revenue', sa.Numeric(precision=15, scale=2), nullable=True),
        sa.Column('cogs', sa.Numeric(precision=15, scale=2), nullable=True),
        sa.Column('gross_profit', sa.Numeric(precision=15, scale=2), nullable=True),
        sa.Column('quantity_sold', sa.Integer(), nullable=True),
        sa.Column('contribution_percentage', sa.Numeric(precision=8, scale=2), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('category', 'period_start', 'period_type', name='uq_category_performance_period'),
    )
    op.create_index('ix_category_performance_category_period', 'category_performance_summary', ['category', 'period_start'])

    op.create_table(
        'activity_logs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=True),
        sa.Column('action_type', sa.String(length=80), nullable=False),
        sa.Column('entity_type', sa.String(length=80), nullable=False),
        sa.Column('entity_id', sa.Integer(), nullable=True),
        sa.Column('old_value', sa.JSON(), nullable=True),
        sa.Column('new_value', sa.JSON(), nullable=True),
        sa.Column('timestamp', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_activity_logs_action_timestamp', 'activity_logs', ['action_type', 'timestamp'])
    op.create_index('ix_activity_logs_entity_timestamp', 'activity_logs', ['entity_type', 'entity_id', 'timestamp'])
    op.create_index('ix_activity_logs_user_timestamp', 'activity_logs', ['user_id', 'timestamp'])
    op.create_index(op.f('ix_activity_logs_timestamp'), 'activity_logs', ['timestamp'])
    op.create_index(op.f('ix_activity_logs_user_id'), 'activity_logs', ['user_id'])


def downgrade():
    op.drop_index(op.f('ix_activity_logs_user_id'), table_name='activity_logs')
    op.drop_index(op.f('ix_activity_logs_timestamp'), table_name='activity_logs')
    op.drop_index('ix_activity_logs_user_timestamp', table_name='activity_logs')
    op.drop_index('ix_activity_logs_entity_timestamp', table_name='activity_logs')
    op.drop_index('ix_activity_logs_action_timestamp', table_name='activity_logs')
    op.drop_table('activity_logs')
    op.drop_index('ix_category_performance_category_period', table_name='category_performance_summary')
    op.drop_table('category_performance_summary')
    op.drop_index('ix_product_performance_velocity', table_name='product_performance_summary')
    op.drop_index('ix_product_performance_product_period', table_name='product_performance_summary')
    op.drop_table('product_performance_summary')
    op.drop_index(op.f('ix_monthly_finance_summary_branch_id'), table_name='monthly_finance_summary')
    op.drop_index('ix_monthly_finance_summary_period_branch', table_name='monthly_finance_summary')
    op.drop_table('monthly_finance_summary')
    op.drop_index(op.f('ix_daily_sales_summary_branch_id'), table_name='daily_sales_summary')
    op.drop_index('ix_daily_sales_summary_date_branch', table_name='daily_sales_summary')
    op.drop_table('daily_sales_summary')
