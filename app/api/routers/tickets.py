from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Comment, Ticket
from app.schemas.comment import CommentCreate, CommentRead, CommentWithAuthor
from app.schemas.ticket import TicketCreate, TicketListQuery, TicketPage, TicketPatch, TicketRead, TicketUpdate
from app.services import comments as comment_service
from app.services import tickets as service

router = APIRouter(responses={503: {"description": "Database unavailable"}})


@router.post(
    "",
    status_code=201,
    response_model=TicketRead,
    summary="Создать заявку",
    description="Принимает название, описание, приоритет и необязательного владельца.",
    responses={404: {"description": "User not found"}},
)
def create_ticket(data: TicketCreate, session: Session = Depends(get_db)) -> Ticket:
    return service.create_ticket(session, data)


@router.get(
    "",
    response_model=TicketPage,
    summary="Поиск и список заявок",
    description="Комбинируемые фильтры, поиск, сортировка и постраничная выдача с владельцами.",
)
def list_tickets(
    query: Annotated[TicketListQuery, Query()], session: Session = Depends(get_db)
) -> TicketPage:
    return service.list_tickets(session, query)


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
    description="Заменяет пользовательские поля с проверкой перехода статуса. ID и время создания сохраняются.",
    responses={404: {"description": "Ticket or user not found"}, 409: {"description": "Недопустимый переход"}},
)
def replace_ticket(
    ticket_id: int, data: TicketUpdate, session: Session = Depends(get_db)
) -> Ticket:
    return service.replace_ticket(session, ticket_id, data)


@router.patch(
    "/{ticket_id}",
    response_model=TicketRead,
    summary="Обновить заявку",
    description="Частично изменяет переданные поля заявки с проверкой перехода статуса.",
    responses={404: {"description": "Ticket or user not found"}, 409: {"description": "Недопустимый переход"}},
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

@router.post(
    "/{ticket_id}/comments",
    status_code=201,
    response_model=CommentRead,
    summary="Добавить комментарий",
    description="Комментарий от существующего пользователя к существующей заявке.",
    responses={404: {"description": "Ticket or user not found"}},
)
def create_comment(
    ticket_id: int, data: CommentCreate, session: Session = Depends(get_db)
) -> Comment:
    return comment_service.create_comment(session, ticket_id, data)


@router.get(
    "/{ticket_id}/comments",
    response_model=list[CommentWithAuthor],
    summary="Список комментариев",
    responses={404: {"description": "Ticket not found"}},
)
def list_comments(ticket_id: int, session: Session = Depends(get_db)) -> list[Comment]:
    return comment_service.list_comments(session, ticket_id)
