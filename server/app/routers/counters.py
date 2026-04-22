from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from ..community_data import get_counters_with_totals, get_or_create_user_id, set_schema_ctx, user_has_bookmark
from ..db import connection, require_safe_schema_name, set_search_path_public_only
from ..deps import CurrentUserId, get_user_email

router = APIRouter(prefix="/communities", tags=["counters"])


class CounterRow(BaseModel):
    id: int
    name: str
    type: str
    total: float
    my_count: float
    my_rank: int
    my_pending: float


@router.get("/{schema}/counters", response_model=list[CounterRow])
def list_counters(
    schema: str,
    _uid: CurrentUserId,
    email: Annotated[str, Depends(get_user_email)],
) -> list[CounterRow]:
    s = require_safe_schema_name(schema)
    with connection() as conn:
        with conn.begin():
            set_search_path_public_only(conn)
            if not user_has_bookmark(conn, _uid, s):
                raise HTTPException(
                    status.HTTP_403_FORBIDDEN, "Not a member of this community"
                )
            set_schema_ctx(conn, s)
            cid = get_or_create_user_id(conn, email)
            rows = get_counters_with_totals(conn, cid)
    out: list[CounterRow] = []
    for r in rows:
        c_id, name, c_type, total, my_c, my_r, my_p = r
        out.append(
            CounterRow(
                id=int(c_id),
                name=str(name),
                type=str(c_type),
                total=float(total or 0),
                my_count=float(my_c or 0),
                my_rank=int(my_r or 0),
                my_pending=float(my_p or 0),
            )
        )
    return out
