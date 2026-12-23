"""season mode: seasons and their games"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None

TABLES = ("seasons", "season_games")


def lock_down(table: str) -> None:
    """Row level security, and no direct access for Supabase's public roles where they exist."""
    op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
    for role in ("anon", "authenticated"):
        op.execute(
            f"DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{role}') "
            f"THEN REVOKE ALL ON {table} FROM {role}; END IF; END $$"
        )


def upgrade() -> None:
    uid = postgresql.UUID(as_uuid=True)
    op.create_table(
        "seasons",
        sa.Column("id", uid, primary_key=True),
        sa.Column("progress_id", uid, sa.ForeignKey("player_progress.id"), nullable=False),
        sa.Column("number", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(10), nullable=False),
        sa.Column("difficulty", sa.String(6), nullable=False),
        sa.Column("seed", sa.String(32), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_seasons_progress_id", "seasons", ["progress_id"])
    op.create_index(
        "uq_active_season",
        "seasons",
        ["progress_id"],
        unique=True,
        postgresql_where=sa.text("status = 'active'"),
    )
    op.create_table(
        "season_games",
        sa.Column("season_id", uid, sa.ForeignKey("seasons.id"), primary_key=True),
        sa.Column("game", sa.Integer(), primary_key=True),
        sa.Column("seed", sa.String(32), nullable=False),
        sa.Column("opponent", postgresql.JSONB(), nullable=False),
        sa.Column("snapshot", postgresql.JSONB(), nullable=False),
        sa.Column("trivia", postgresql.JSONB(), nullable=False),
        sa.Column("result", postgresql.JSONB()),
    )
    for table in TABLES:
        lock_down(table)


def downgrade() -> None:
    for table in reversed(TABLES):
        op.drop_table(table)
