"""cards and card photos"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "cards",
        sa.Column("card_id", sa.String(), primary_key=True),
        sa.Column("player_id", sa.String(), sa.ForeignKey("players.player_id"), nullable=False),
        sa.Column("display_name", sa.String(), nullable=False),
        sa.Column("position", sa.String(), nullable=False),
        sa.Column("team_at_edition", sa.String(), sa.ForeignKey("teams.team_id")),
        sa.Column("card_series", sa.String(12), nullable=False),
        sa.Column("season_year", sa.Integer()),
        sa.Column("overall_rating", sa.Integer(), nullable=False),
        sa.Column("rating_source", sa.String(16), nullable=False),
        sa.Column("rating_formula_version", sa.String(8), nullable=False),
        sa.Column("source_reference", sa.String(), nullable=False),
        sa.Column("rarity", sa.String(10), nullable=False),
        sa.Column("artwork_key", sa.String(), nullable=False),
        sa.Column("attributes", postgresql.JSONB(), nullable=False),
        sa.Column("inputs", postgresql.JSONB(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.CheckConstraint("overall_rating BETWEEN 0 AND 99", name="ck_cards_rating"),
    )
    op.create_index("ix_cards_player_id", "cards", ["player_id"])
    op.create_table(
        "card_photos",
        sa.Column("player_id", sa.String(), sa.ForeignKey("players.player_id"), primary_key=True),
        sa.Column("url", sa.String(), nullable=False),
        sa.Column("author", sa.String(), nullable=False),
        sa.Column("license", sa.String(), nullable=False),
        sa.Column("page_url", sa.String(), nullable=False),
        sa.Column("action", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    for t in ("cards", "card_photos"):
        op.execute(f"ALTER TABLE {t} ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    op.drop_table("card_photos")
    op.drop_table("cards")
