from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import text

from .db import connection, set_search_path_public_only
from .security import decode_token

security = HTTPBearer(auto_error=False)


def get_token(
    cred: Annotated[HTTPAuthorizationCredentials | None, Depends(security)],
) -> str:
    if cred is None or not cred.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )
    return cred.credentials


def get_current_user_id(token: Annotated[str, Depends(get_token)]) -> int:
    try:
        data = decode_token(token)
        uid = data.get("uid")
        if uid is not None:
            return int(uid)
    except Exception:
        pass
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token",
    )


def get_user_email(user_id: Annotated[int, Depends(get_current_user_id)]) -> str:
    with connection() as conn:
        set_search_path_public_only(conn)
        row = conn.execute(
            text("SELECT email FROM public.app_user WHERE id = :id"),
            {"id": user_id},
        ).fetchone()
        if not row:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "User not found")
        return str(row[0])


CurrentUserId = Annotated[int, Depends(get_current_user_id)]
