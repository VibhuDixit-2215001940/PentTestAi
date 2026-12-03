import uuid
from fastapi import HTTPException


def parse_uuid(id_str: str, label: str = "ID") -> uuid.UUID:
    if not id_str:
        raise HTTPException(status_code=400, detail=f"Invalid {label} format: {id_str}")
    try:
        return uuid.UUID(str(id_str))
    except (ValueError, AttributeError, TypeError):
        raise HTTPException(status_code=400, detail=f"Invalid {label} format: {id_str}")
