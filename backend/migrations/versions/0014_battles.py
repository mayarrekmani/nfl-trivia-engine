"""card battles: one ladder row per player"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "battle_progress",
        sa.Column(
            "progress_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("player_progress.id"),
            primary_key=True,
        ),
        sa.Column("stars", postgresql.JSONB(), nullable=False),
        sa.Column("current", postgresql.JSONB()),
    )
    op.execute("ALTER TABLE battle_progress ENABLE ROW LEVEL SECURITY")
    for role in ("anon", "authenticated"):  # Supabase's public roles, where they exist
        op.execute(
            f"DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{role}') "
            f"THEN REVOKE ALL ON battle_progress FROM {role}; END IF; END $$"
        )


def downgrade() -> None:
    op.drop_table("battle_progress")
