"""shopping list status and primary

Revision ID: 0002_shopping_list_status
Revises: 0001_initial_schema
Create Date: 2026-12-17 00:00:00.000000
"""

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "0002_shopping_list_status"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "shopping_lists",
        sa.Column("store_type", sa.String(length=100), nullable=True),
    )
    op.add_column(
        "shopping_lists",
        sa.Column("status", sa.String(length=20), nullable=False, server_default="open"),
    )
    op.add_column(
        "shopping_lists",
        sa.Column("is_primary", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.add_column(
        "shopping_lists",
        sa.Column("completed_at", sa.DateTime(), nullable=True),
    )
    op.create_index(
        "ux_shopping_lists_household_primary",
        "shopping_lists",
        ["household_id"],
        unique=True,
        sqlite_where=sa.text("is_primary"),
        postgresql_where=sa.text("is_primary"),
    )


def downgrade() -> None:
    op.drop_index(
        "ux_shopping_lists_household_primary", table_name="shopping_lists"
    )
    with op.batch_alter_table("shopping_lists") as batch_op:
        batch_op.drop_column("completed_at")
        batch_op.drop_column("is_primary")
        batch_op.drop_column("status")
        batch_op.drop_column("store_type")
