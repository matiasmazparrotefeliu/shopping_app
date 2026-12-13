"""initial schema

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-13 00:00:00.000000
"""

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "shopping_lists",
        sa.Column("id", sa.Integer(), nullable=False, autoincrement=True),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("household_id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_shopping_lists_household_id"),
        "shopping_lists",
        ["household_id"],
        unique=False,
    )

    op.create_table(
        "shopping_list_items",
        sa.Column("id", sa.Integer(), nullable=False, autoincrement=True),
        sa.Column("shopping_list_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("quantity", sa.String(length=50), nullable=False),
        sa.Column("supply_id", sa.UUID(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["shopping_list_id"], ["shopping_lists.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_shopping_list_items_shopping_list_id"),
        "shopping_list_items",
        ["shopping_list_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_shopping_list_items_shopping_list_id"),
        table_name="shopping_list_items",
    )
    op.drop_table("shopping_list_items")
    op.drop_index(
        op.f("ix_shopping_lists_household_id"),
        table_name="shopping_lists",
    )
    op.drop_table("shopping_lists")
