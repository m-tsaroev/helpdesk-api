from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, Response

from models import Ticket
from schemas import TicketCreate, TicketPatch, TicketRead, TicketUpdate

app = FastAPI(title="Helpdesk API", version="0.3.0")

tickets: list[Ticket] = []
next_ticket_id = 1


@app.get("/", summary="Название проекта", description="Возвращает название Helpdesk API.")
def root() -> dict[str, str]:
    return {"message": "Helpdesk API"}


@app.get("/health", summary="Состояние сервера", description="Проверяет доступность приложения.")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/info", summary="Информация о проекте", description="Возвращает версию и описание API.")
def info() -> dict[str, str]:
    return {
        "version": app.version,
        "description": "Система обработки заявок технической поддержки",
    }


@app.get("/time", summary="Время сервера", description="Возвращает локальное время в формате ISO 8601.")
def server_time() -> dict[str, str]:
    return {"time": datetime.now().astimezone().isoformat()}


def find_ticket(ticket_id: int) -> Ticket:
    for ticket in tickets:
        if ticket.id == ticket_id:
            return ticket
    raise HTTPException(status_code=404, detail="Ticket not found")


@app.post(
    "/tickets",
    status_code=201,
    response_model=TicketRead,
    summary="Создать заявку",
    description="Принимает название, описание и приоритет. ID, статус new и время создания назначает сервер.",
)
async def create_ticket(data: TicketCreate) -> Ticket:
    global next_ticket_id

    ticket = Ticket(
        id=next_ticket_id,
        status="new",
        created_at=datetime.now(timezone.utc),
        **data.model_dump(),
    )
    next_ticket_id += 1
    tickets.append(ticket)
    return ticket


@app.get(
    "/tickets",
    response_model=list[TicketRead],
    summary="Список заявок",
    description="Возвращает все заявки, хранящиеся в памяти сервера.",
)
async def list_tickets() -> list[Ticket]:
    return tickets


@app.get(
    "/tickets/count",
    response_model=dict[str, int],
    summary="Количество заявок",
    description="Возвращает текущее количество заявок.",
)
async def count_tickets() -> dict[str, int]:
    return {"count": len(tickets)}


@app.get(
    "/tickets/{ticket_id}",
    response_model=TicketRead,
    summary="Получить заявку",
    description="Возвращает заявку по её идентификатору или ошибку 404.",
    responses={404: {"description": "Ticket not found"}},
)
async def get_ticket(ticket_id: int) -> Ticket:
    return find_ticket(ticket_id)


@app.put(
    "/tickets/{ticket_id}",
    response_model=TicketRead,
    summary="Заменить заявку",
    description="Заменяет пользовательские поля заявки. ID и время создания сохраняются.",
    responses={404: {"description": "Ticket not found"}},
)
async def replace_ticket(ticket_id: int, data: TicketUpdate) -> Ticket:
    ticket = find_ticket(ticket_id)
    updated_ticket = Ticket(id=ticket.id, created_at=ticket.created_at, **data.model_dump())
    tickets[tickets.index(ticket)] = updated_ticket
    return updated_ticket


@app.patch(
    "/tickets/{ticket_id}",
    response_model=TicketRead,
    summary="Обновить заявку",
    description="Частично изменяет переданные поля заявки. Все остальные поля сохраняются.",
    responses={404: {"description": "Ticket not found"}},
)
async def patch_ticket(ticket_id: int, data: TicketPatch) -> Ticket:
    ticket = find_ticket(ticket_id)
    updated_ticket = ticket.model_copy(update=data)
    tickets[tickets.index(ticket)] = updated_ticket
    return updated_ticket


@app.delete(
    "/tickets/{ticket_id}",
    status_code=204,
    summary="Удалить заявку",
    description="Удаляет заявку по идентификатору. При успехе возвращает 204 без тела ответа.",
    responses={404: {"description": "Ticket not found"}},
)
async def delete_ticket(ticket_id: int) -> Response:
    tickets.remove(find_ticket(ticket_id))
    return Response(status_code=204)
