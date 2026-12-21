"""player fame and difficulty tiers"""

import sqlalchemy as sa
from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "player_fame",
        sa.Column("player_id", sa.String(), sa.ForeignKey("players.player_id"), primary_key=True),
        sa.Column("fame_score", sa.Numeric(5, 2), nullable=False),
        sa.Column("tier", sa.String(6), nullable=False),
        sa.Column("sources", sa.String(), nullable=False),
    )
    op.execute("ALTER TABLE player_fame ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    op.drop_table("player_fame")
