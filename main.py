from datetime import datetime

from fastapi import FastAPI

app = FastAPI(title="Helpdesk API", version="0.1.0")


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
