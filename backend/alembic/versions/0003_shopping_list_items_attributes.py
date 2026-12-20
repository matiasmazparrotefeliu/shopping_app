"""shopping list items attributes

Revision ID: 0003_shopping_list_items_attributes
Revises: 0002_shopping_list_status
Create Date: 2026-12-19 00:00:00.000000
"""

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "0003_shopping_list_items_attributes"
down_revision = "0002_shopping_list_status"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("shopping_list_items") as batch_op:
        batch_op.alter_column(
            "name",
            existing_type=sa.String(length=200),
            type_=sa.String(length=100),
            existing_nullable=False,
        )
        batch_op.alter_column(
            "quantity",
            existing_type=sa.String(length=50),
            type_=sa.Float(),
            existing_nullable=False,
            nullable=True,
        )
        batch_op.add_column(
            sa.Column(
                "normalized_name", sa.String(length=200), nullable=False,
                server_default="",
            )
        )
        batch_op.add_column(
            sa.Column(
                "category", sa.String(length=30), nullable=False,
                server_default="otros",
            )
        )
        batch_op.add_column(
            sa.Column("unit", sa.String(length=5), nullable=True)
        )
        batch_op.add_column(
            sa.Column("notes", sa.String(length=140), nullable=True)
        )
        batch_op.add_column(
            sa.Column(
                "is_purchased", sa.Boolean(), nullable=False,
                server_default=sa.false(),
            )
        )
        batch_op.add_column(
            sa.Column("purchased_at", sa.DateTime(), nullable=True)
        )

    # Backfill normalized_name from name (lower + trim).
    op.execute(
        "UPDATE shopping_list_items SET normalized_name = lower(trim(name)) "
        "WHERE normalized_name = '' OR normalized_name IS NULL"
    )

    op.create_index(
        "ix_shopping_list_items_list_normalized",
        "shopping_list_items",
        ["shopping_list_id", "normalized_name"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_shopping_list_items_list_normalized", table_name="shopping_list_items"
    )
    with op.batch_alter_table("shopping_list_items") as batch_op:
        batch_op.drop_column("purchased_at")
        batch_op.drop_column("is_purchased")
        batch_op.drop_column("notes")
        batch_op.drop_column("unit")
        batch_op.drop_column("category")
        batch_op.drop_column("normalized_name")
        batch_op.alter_column(
            "quantity",
            existing_type=sa.Float(),
            type_=sa.String(length=50),
            existing_nullable=True,
            nullable=False,
        )
        batch_op.alter_column(
            "name",
            existing_type=sa.String(length=100),
            type_=sa.String(length=200),
            existing_nullable=False,
        )
