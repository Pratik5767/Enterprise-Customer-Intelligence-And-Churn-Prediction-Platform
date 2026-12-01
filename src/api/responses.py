from typing import Any, Optional
from pydantic import BaseModel
from src.api.utils import to_jsonable



class Envelope(BaseModel):
    status: str
    data: Any = None
    error: Optional[dict] = None
    meta: Optional[dict] = None


def ok(data=None, meta=None) -> dict:
    return {
        "status": "success", 
        "data": to_jsonable(data), 
        "error": None, 
        "meta": to_jsonable(meta)
    }


def fail(code: str, message: str, details=None) -> dict:
    return {
        "status": "error", 
        "data": None,
        "error": {
            "code": code, 
            "message": message, 
            "details": to_jsonable(details)
        }, "meta": None
    }


def page_meta(total: int, limit: int, offset: int) -> dict:
    return {
        "total": int(total), 
        "limit": limit, 
        "offset": offset
    }

