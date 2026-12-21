import logging
from datetime import datetime, timezone

from fastapi import HTTPException

from app.models import Ticket
from app.schemas.ticket import TicketCreate, TicketPatch, TicketUpdate

logger = logging.getLogger(__name__)
tickets: list[Ticket] = []
next_ticket_id = 1


def get_ticket_or_404(ticket_id: int) -> Ticket:
    for ticket in tickets:
        if ticket.id == ticket_id:
            return ticket
    raise HTTPException(status_code=404, detail="Ticket not found")


def create_ticket(data: TicketCreate) -> Ticket:
    global next_ticket_id

    ticket = Ticket(
        id=next_ticket_id,
        status="new",
        created_at=datetime.now(timezone.utc),
        **data.model_dump(),
    )
    next_ticket_id += 1
    tickets.append(ticket)
    logger.info("Ticket created: id=%s", ticket.id)
    return ticket


def list_tickets() -> list[Ticket]:
    return tickets.copy()


def count_tickets() -> int:
    return len(tickets)


def replace_ticket(ticket_id: int, data: TicketUpdate) -> Ticket:
    ticket = get_ticket_or_404(ticket_id)
    updated_ticket = Ticket(id=ticket.id, created_at=ticket.created_at, **data.model_dump())
    tickets[tickets.index(ticket)] = updated_ticket
    return updated_ticket


def patch_ticket(ticket_id: int, data: TicketPatch) -> Ticket:
    ticket = get_ticket_or_404(ticket_id)
    updated_ticket = ticket.model_copy(update=data)
    tickets[tickets.index(ticket)] = updated_ticket
    return updated_ticket


def delete_ticket(ticket_id: int) -> None:
    tickets.remove(get_ticket_or_404(ticket_id))
    logger.info("Ticket deleted: id=%s", ticket_id)
