from datetime import datetime

from fastapi import FastAPI, HTTPException, Response

from models import Ticket, TicketCreate, TicketPatch, TicketUpdate

app = FastAPI(title="Helpdesk API", version="0.2.0")

tickets: list[Ticket] = []
next_ticket_id = 1


@app.get("/")
def root() -> dict[str, str]:
    return {"message": "Helpdesk API"}


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/info")
def info() -> dict[str, str]:
    return {
        "version": app.version,
        "description": "Система обработки заявок технической поддержки",
    }


@app.get("/time")
def server_time() -> dict[str, str]:
    return {"time": datetime.now().astimezone().isoformat()}


def find_ticket(ticket_id: int) -> Ticket:
    for ticket in tickets:
        if ticket.id == ticket_id:
            return ticket
    raise HTTPException(status_code=404, detail="Ticket not found")


@app.post("/tickets", status_code=201)
async def create_ticket(data: TicketCreate) -> Ticket:
    global next_ticket_id

    ticket = Ticket(id=next_ticket_id, status="new", **data.model_dump())
    next_ticket_id += 1
    tickets.append(ticket)
    return ticket


@app.get("/tickets")
async def list_tickets() -> list[Ticket]:
    return tickets


@app.get("/tickets/count")
async def count_tickets() -> dict[str, int]:
    return {"count": len(tickets)}


@app.get("/tickets/{ticket_id}", responses={404: {"description": "Ticket not found"}})
async def get_ticket(ticket_id: int) -> Ticket:
    return find_ticket(ticket_id)


@app.put("/tickets/{ticket_id}", responses={404: {"description": "Ticket not found"}})
async def replace_ticket(ticket_id: int, data: TicketUpdate) -> Ticket:
    ticket = find_ticket(ticket_id)
    updated_ticket = Ticket(id=ticket.id, **data.model_dump())
    tickets[tickets.index(ticket)] = updated_ticket
    return updated_ticket


@app.patch("/tickets/{ticket_id}", responses={404: {"description": "Ticket not found"}})
async def patch_ticket(ticket_id: int, data: TicketPatch) -> Ticket:
    ticket = find_ticket(ticket_id)
    updated_ticket = ticket.model_copy(update=data.model_dump(exclude_unset=True))
    tickets[tickets.index(ticket)] = updated_ticket
    return updated_ticket


@app.delete("/tickets/{ticket_id}", status_code=204, responses={404: {"description": "Ticket not found"}})
async def delete_ticket(ticket_id: int) -> Response:
    tickets.remove(find_ticket(ticket_id))
    return Response(status_code=204)
