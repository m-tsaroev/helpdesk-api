from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Identity, Integer, String, Text, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Ticket(Base):
    __tablename__ = "tickets"
    __table_args__ = (
        CheckConstraint("char_length(title) >= 3", name="tickets_title_check"),
        CheckConstraint("char_length(description) >= 10", name="tickets_description_check"),
        CheckConstraint(
            "status IN ('new', 'in_progress', 'resolved', 'closed')",
            name="tickets_status_check",
        ),
        CheckConstraint(
            "priority IN ('low', 'normal', 'high')", name="tickets_priority_check"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'new'"))
    priority: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'normal'"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
        onupdate=func.now(),
    )
    category: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'general'"))
