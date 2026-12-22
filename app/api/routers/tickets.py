from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Ticket
from app.schemas.ticket import TicketCreate, TicketPatch, TicketRead, TicketUpdate
from app.services import tickets as service

router = APIRouter(responses={503: {"description": "Database unavailable"}})


@router.post(
    "",
    status_code=201,
    response_model=TicketRead,
    summary="Создать заявку",
    description="Принимает название, описание и приоритет. ID, статус new и время создания назначает сервер.",
)
def create_ticket(data: TicketCreate, session: Session = Depends(get_db)) -> Ticket:
    return service.create_ticket(session, data)


@router.get(
    "",
    response_model=list[TicketRead],
    summary="Список заявок",
    description="Возвращает все заявки, сохранённые в PostgreSQL.",
)
def list_tickets(session: Session = Depends(get_db)) -> list[Ticket]:
    return service.list_tickets(session)


@router.get(
    "/count",
    response_model=dict[str, int],
    summary="Количество заявок",
    description="Возвращает текущее количество заявок.",
)
def count_tickets(session: Session = Depends(get_db)) -> dict[str, int]:
    return {"count": service.count_tickets(session)}


@router.get(
    "/{ticket_id}",
    response_model=TicketRead,
    summary="Получить заявку",
    description="Возвращает заявку по её идентификатору или ошибку 404.",
    responses={404: {"description": "Ticket not found"}},
)
def get_ticket(ticket_id: int, session: Session = Depends(get_db)) -> Ticket:
    return service.get_ticket_or_404(session, ticket_id)


@router.put(
    "/{ticket_id}",
    response_model=TicketRead,
    summary="Заменить заявку",
    description="Заменяет пользовательские поля заявки. ID и время создания сохраняются.",
    responses={404: {"description": "Ticket not found"}},
)
def replace_ticket(
    ticket_id: int, data: TicketUpdate, session: Session = Depends(get_db)
) -> Ticket:
    return service.replace_ticket(session, ticket_id, data)


@router.patch(
    "/{ticket_id}",
    response_model=TicketRead,
    summary="Обновить заявку",
    description="Частично изменяет переданные поля заявки. Все остальные поля сохраняются.",
    responses={404: {"description": "Ticket not found"}},
)
def patch_ticket(
    ticket_id: int, data: TicketPatch, session: Session = Depends(get_db)
) -> Ticket:
    return service.patch_ticket(session, ticket_id, data)


@router.delete(
    "/{ticket_id}",
    status_code=204,
    summary="Удалить заявку",
    description="Удаляет заявку по идентификатору. При успехе возвращает 204 без тела ответа.",
    responses={404: {"description": "Ticket not found"}},
)
def delete_ticket(ticket_id: int, session: Session = Depends(get_db)) -> Response:
    service.delete_ticket(session, ticket_id)
    return Response(status_code=204)
