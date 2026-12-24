"""the Ultimate Run's daily prize: who finished at the top of a day"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0017"
down_revision = "0016"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "daily_prizes",
        sa.Column("day", sa.Date(), primary_key=True),
        sa.Column(
            "progress_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("player_progress.id"),
            primary_key=True,
        ),
        sa.Column("rank", sa.Integer(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
    )
    op.create_index("ix_daily_prizes_progress", "daily_prizes", ["progress_id"])
    op.execute("ALTER TABLE daily_prizes ENABLE ROW LEVEL SECURITY")
    for role in ("anon", "authenticated"):  # Supabase's public roles, where they exist
        op.execute(
            f"DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{role}') "
            f"THEN REVOKE ALL ON daily_prizes FROM {role}; END IF; END $$"
        )


def downgrade() -> None:
    op.drop_table("daily_prizes")
