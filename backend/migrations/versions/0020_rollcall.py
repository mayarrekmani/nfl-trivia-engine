"""Roll Call attempts: one ranked per player and day, with its result"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0020"
down_revision = "0019"
branch_labels = None
depends_on = None

UUID = postgresql.UUID(as_uuid=True)


def upgrade() -> None:
    op.create_table(
        "rollcall_attempts",
        sa.Column("id", UUID, primary_key=True),
        sa.Column(
            "progress_id",
            UUID,
            sa.ForeignKey("player_progress.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("day", sa.Date, nullable=False),
        sa.Column("puzzle_id", sa.String(64), nullable=False),
        sa.Column("ranked", sa.Boolean, nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
        sa.Column("found", postgresql.JSONB, nullable=False),
        sa.Column("wrong", postgresql.JSONB, nullable=False),
        sa.Column("correct", sa.Integer, nullable=False),
        sa.Column("score", sa.Integer, nullable=False),
        sa.Column("paid", postgresql.JSONB),
    )
    op.create_index(
        "uq_rollcall_ranked",
        "rollcall_attempts",
        ["progress_id", "day"],
        unique=True,
        postgresql_where=sa.text("ranked"),
    )
    op.create_index("ix_rollcall_day", "rollcall_attempts", ["day", "score"])
    op.execute("ALTER TABLE rollcall_attempts ENABLE ROW LEVEL SECURITY")
    for role in ("anon", "authenticated"):  # Supabase's public roles, where they exist
        op.execute(
            f"DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{role}') "
            f"THEN REVOKE ALL ON rollcall_attempts FROM {role}; END IF; END $$"
        )


def downgrade() -> None:
    op.drop_table("rollcall_attempts")
