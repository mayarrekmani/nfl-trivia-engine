"""online card battles: a saved hand per account and the results that make the ladder"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0016"
down_revision = "0015"
branch_labels = None
depends_on = None


def _lock(table: str) -> None:
    op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
    for role in ("anon", "authenticated"):  # Supabase's public roles, where they exist
        op.execute(
            f"DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{role}') "
            f"THEN REVOKE ALL ON {table} FROM {role}; END IF; END $$"
        )


def upgrade() -> None:
    uid = postgresql.UUID(as_uuid=True)
    op.create_table(
        "battle_hands",
        sa.Column("progress_id", uid, sa.ForeignKey("player_progress.id"), primary_key=True),
        sa.Column("power", sa.Float(), nullable=False),
        sa.Column("cards", postgresql.JSONB(), nullable=False),
    )
    op.create_index("ix_battle_hands_power", "battle_hands", ["power"])
    op.create_table(
        "battle_results",
        sa.Column("id", uid, primary_key=True),
        sa.Column("progress_id", uid, sa.ForeignKey("player_progress.id"), nullable=False),
        sa.Column("opponent_id", uid, nullable=False),
        sa.Column("result", sa.String(4), nullable=False),
        sa.Column("trophies", sa.Integer(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
    )
    op.create_index("ix_battle_results_progress", "battle_results", ["progress_id", "created_at"])
    _lock("battle_hands")
    _lock("battle_results")


def downgrade() -> None:
    op.drop_table("battle_results")
    op.drop_table("battle_hands")
