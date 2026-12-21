from datetime import datetime

from pydantic import BaseModel

from app.schemas.ticket import TicketDescription, TicketPriority, TicketStatus, TicketTitle


class Ticket(BaseModel):
    id: int
    title: TicketTitle
    description: TicketDescription
    status: TicketStatus
    priority: TicketPriority
    created_at: datetime
