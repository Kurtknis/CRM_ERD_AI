from typing import Any, Optional


def ok(data: Any = None, status_code: int = 200, meta: Optional[dict] = None):
    """
    Standard success response envelope.
    Keep `data` identical to previous return shapes where possible.
    """
    payload = {"success": True, "data": data}
    if meta is not None:
        payload["meta"] = meta
    return payload, status_code


def fail(message: str, status_code: int = 400, code: str = "BAD_REQUEST", details: Any = None):
    """
    Standard error response envelope.
    Also includes legacy top-level `error` for backward compatibility.
    """
    payload = {
        "success": False,
        "error": message,  # legacy compatibility
        "code": code,
        "details": details,
    }
    return payload, status_code


# Backward compatibility aliases
def success(data: Any = None, message: str = "Success", status_code: int = 200):
    """Backward compatibility alias for ok()"""
    return ok(data=data, status_code=status_code, meta={"message": message})


def error(message: str = "Error", code: str = "ERROR", details: Any = None, status_code: int = 400):
    """Backward compatibility alias for fail()"""
    return fail(message=message, code=code, details=details, status_code=status_code)

