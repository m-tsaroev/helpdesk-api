"""Add the last update time to tickets."""

from alembic import op
import sqlalchemy as sa

revision = "65a8c06a35d2"
down_revision = "8985896755df"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "tickets",
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column("tickets", "updated_at")
