from dataclasses import dataclass
from typing import Any, Optional


@dataclass
class ApiError(Exception):
    """
    Enterprise API Error.

    We keep it lightweight and serializable so all routes can raise ApiError and let the
    app-wide handler format the JSON response consistently.
    """

    message: str
    status_code: int = 400
    code: str = "BAD_REQUEST"
    details: Optional[Any] = None

    def to_dict(self):
        return {
            "message": self.message,
            "code": self.code,
            "details": self.details,
        }

