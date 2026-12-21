"""player progress and XP awards"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None

UUID = postgresql.UUID(as_uuid=True)


def _created() -> sa.Column[object]:
    return sa.Column(
        "created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
    )


def upgrade() -> None:
    op.create_table(
        "player_progress",
        sa.Column("id", UUID, primary_key=True),
        sa.Column("account_id", UUID, sa.ForeignKey("accounts.id"), unique=True),
        sa.Column("state", postgresql.JSONB(), nullable=False),
        _created(),
    )
    op.create_table(
        "xp_awards",
        sa.Column("question_id", UUID, primary_key=True),
        sa.Column("progress_id", UUID, sa.ForeignKey("player_progress.id"), nullable=False),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("mode", sa.String(), nullable=False),
        sa.Column("xp", sa.Integer(), nullable=False),
        sa.Column("correct", sa.Integer(), nullable=False),
        _created(),
    )
    op.create_index("ix_xp_awards_progress_day", "xp_awards", ["progress_id", "day"])
    for table in ("player_progress", "xp_awards"):
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    op.drop_table("xp_awards")
    op.drop_table("player_progress")
