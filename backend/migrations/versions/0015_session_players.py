"""which anonymous browser started a game session"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0015"
down_revision = "0014"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "session_players",
        sa.Column(
            "session_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("game_sessions.id"),
            primary_key=True,
        ),
        sa.Column("player", postgresql.UUID(as_uuid=True), nullable=False),
    )
    op.execute("ALTER TABLE session_players ENABLE ROW LEVEL SECURITY")
    for role in ("anon", "authenticated"):  # Supabase's public roles, where they exist
        op.execute(
            f"DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{role}') "
            f"THEN REVOKE ALL ON session_players FROM {role}; END IF; END $$"
        )


def downgrade() -> None:
    op.drop_table("session_players")
