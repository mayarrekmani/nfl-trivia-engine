"""aggregate daily counters: how often, never who"""

import sqlalchemy as sa
from alembic import op

revision = "0018"
down_revision = "0017"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "daily_counts",
        sa.Column("day", sa.Date(), primary_key=True),
        sa.Column("name", sa.String(32), primary_key=True),
        sa.Column("n", sa.Integer(), nullable=False),
    )
    op.execute("ALTER TABLE daily_counts ENABLE ROW LEVEL SECURITY")
    for role in ("anon", "authenticated"):  # Supabase's public roles, where they exist
        op.execute(
            f"DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{role}') "
            f"THEN REVOKE ALL ON daily_counts FROM {role}; END IF; END $$"
        )


def downgrade() -> None:
    op.drop_table("daily_counts")
