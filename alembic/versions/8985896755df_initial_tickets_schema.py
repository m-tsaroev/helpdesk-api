"""Initial tickets schema, matching the table from lab-05."""

from alembic import op
import sqlalchemy as sa

revision = "8985896755df"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "tickets",
        sa.Column("id", sa.Integer(), sa.Identity(always=True), primary_key=True),
        sa.Column("title", sa.String(120), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), server_default=sa.text("'new'"), nullable=False),
        sa.Column("priority", sa.Text(), server_default=sa.text("'normal'"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint("char_length(title) >= 3", name="tickets_title_check"),
        sa.CheckConstraint("char_length(description) >= 10", name="tickets_description_check"),
        sa.CheckConstraint(
            "status IN ('new', 'in_progress', 'resolved', 'closed')",
            name="tickets_status_check",
        ),
        sa.CheckConstraint(
            "priority IN ('low', 'normal', 'high')", name="tickets_priority_check"
        ),
    )


def downgrade() -> None:
    op.drop_table("tickets")
