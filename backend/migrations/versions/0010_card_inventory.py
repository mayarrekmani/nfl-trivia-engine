"""per-player card inventory"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "card_inventory",
        sa.Column(
            "progress_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("player_progress.id"),
            primary_key=True,
        ),
        sa.Column("card_id", sa.String(), sa.ForeignKey("cards.card_id"), primary_key=True),
        sa.Column("quantity", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("source", sa.String(16), nullable=False),  # of the first copy
        sa.Column(
            "acquired_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint("quantity >= 1", name="ck_inventory_quantity"),
    )
    op.execute("ALTER TABLE card_inventory ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    op.drop_table("card_inventory")
