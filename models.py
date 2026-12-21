from datetime import datetime

from pydantic import BaseModel

from schemas import TicketDescription, TicketPriority, TicketStatus, TicketTitle


class Ticket(BaseModel):
    id: int
    title: TicketTitle
    description: TicketDescription
    status: TicketStatus
    priority: TicketPriority
    created_at: datetime
