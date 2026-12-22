from fastapi import HTTPException

ALLOWED_TRANSITIONS = {
    "new": {"in_progress"},
    "in_progress": {"resolved"},
    "resolved": {"closed", "in_progress"},
    "closed": set(),
}


def validate_transition(current: str, target: str) -> None:
    if current != target and target not in ALLOWED_TRANSITIONS[current]:
        raise HTTPException(status_code=409, detail="Недопустимый переход")
