import logging

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Ticket
from app.schemas.ticket import TicketCreate, TicketPatch, TicketUpdate

logger = logging.getLogger(__name__)


def get_ticket_or_404(session: Session, ticket_id: int, *, for_update: bool = False) -> Ticket:
    statement = select(Ticket).where(Ticket.id == ticket_id)
    if for_update:
        statement = statement.with_for_update()
    ticket = session.scalar(statement)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket


def create_ticket(session: Session, data: TicketCreate) -> Ticket:
    ticket = Ticket(title=data.title, description=data.description, priority=data.priority)
    session.add(ticket)
    session.flush()
    session.refresh(ticket)
    session.commit()
    logger.info("Ticket created: id=%s", ticket.id)
    return ticket


def list_tickets(session: Session) -> list[Ticket]:
    return list(session.scalars(select(Ticket).order_by(Ticket.id)))


def count_tickets(session: Session) -> int:
    return session.scalar(select(func.count()).select_from(Ticket)) or 0


def replace_ticket(session: Session, ticket_id: int, data: TicketUpdate) -> Ticket:
    ticket = get_ticket_or_404(session, ticket_id, for_update=True)
    for name, value in data.model_dump().items():
        setattr(ticket, name, value)
    session.flush()
    session.refresh(ticket)
    session.commit()
    return ticket


def patch_ticket(session: Session, ticket_id: int, data: TicketPatch) -> Ticket:
    ticket = get_ticket_or_404(session, ticket_id, for_update=True)
    for name, value in data.items():
        setattr(ticket, name, value)
    session.flush()
    session.refresh(ticket)
    session.commit()
    return ticket


def delete_ticket(session: Session, ticket_id: int) -> None:
    ticket = get_ticket_or_404(session, ticket_id, for_update=True)
    session.delete(ticket)
    session.commit()
    logger.info("Ticket deleted: id=%s", ticket_id)
