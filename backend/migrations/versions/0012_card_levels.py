"""upgrade level on owned cards"""

import sqlalchemy as sa
from alembic import op

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "card_inventory", sa.Column("level", sa.Integer(), nullable=False, server_default="0")
    )
    op.create_check_constraint("ck_inventory_level", "card_inventory", "level BETWEEN 0 AND 3")


def downgrade() -> None:
    op.drop_constraint("ck_inventory_level", "card_inventory")
    op.drop_column("card_inventory", "level")
