"""coin ledger and pack openings"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None


def upgrade() -> None:
    pid = postgresql.UUID(as_uuid=True)
    op.create_table(
        "wallet_ledger",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("progress_id", pid, sa.ForeignKey("player_progress.id"), nullable=False),
        sa.Column("amount", sa.Integer(), nullable=False),
        sa.Column("reason", sa.String(16), nullable=False),  # round, pack, (later: upgrade, goal)
        sa.Column("ref", sa.String(64), nullable=False),  # the round or the idempotency key
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint("progress_id", "reason", "ref", name="uq_wallet_ref"),
    )
    op.create_index("ix_wallet_progress_day", "wallet_ledger", ["progress_id", "day"])
    op.create_table(
        "pack_openings",
        sa.Column("progress_id", pid, sa.ForeignKey("player_progress.id"), primary_key=True),
        sa.Column("idem_key", sa.String(64), primary_key=True),
        sa.Column("pack", sa.String(16), nullable=False),
        sa.Column("card_ids", postgresql.JSONB(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    for t in ("wallet_ledger", "pack_openings"):
        op.execute(f"ALTER TABLE {t} ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    op.drop_table("pack_openings")
    op.drop_table("wallet_ledger")
