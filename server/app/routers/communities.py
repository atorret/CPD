import re

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import text

from ..community_data import (
    create_community_schema,
    list_community_schemas_in_db,
    user_has_bookmark,
)
from ..db import connection, require_safe_schema_name, set_search_path_public_only
from ..deps import CurrentUserId
from ..dto import CommunityCardOut, CommunityCreateIn, CommunityJoinIn

router = APIRouter(prefix="/communities", tags=["communities"])


def _normalize_schema(name: str) -> str:
    s = re.sub(r"\s+", "_", (name or "").strip().lower())
    s = re.sub(r"[^a-z0-9_]", "", s)
    if not s or s[0].isdigit():
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "Name must start with a letter a-z"
        )
    return require_safe_schema_name(s)


@router.get("", response_model=list[CommunityCardOut])
def list_mine(user_id: CurrentUserId) -> list[CommunityCardOut]:
    with connection() as conn:
        set_search_path_public_only(conn)
        rows = conn.execute(
            text(
                "SELECT name, schema_name FROM public.user_community "
                "WHERE user_id = :u ORDER BY name"
            ),
            {"u": user_id},
        ).fetchall()
    return [CommunityCardOut(name=str(r[0]), schema_name=str(r[1])) for r in rows]


@router.get("/available", response_model=list[str])
def list_installable(_user_id: CurrentUserId) -> list[str]:
    with connection() as conn:
        return list_community_schemas_in_db(conn)


@router.post("/join", response_model=CommunityCardOut, status_code=201)
def join_community(user_id: CurrentUserId, body: CommunityJoinIn) -> CommunityCardOut:
    schema = require_safe_schema_name(body.schema_name)
    display: str
    with connection() as conn:
        with conn.begin():
            set_search_path_public_only(conn)
            valid = [s for s in list_community_schemas_in_db(conn) if s == schema]
            if not valid:
                raise HTTPException(
                    status.HTTP_400_BAD_REQUEST,
                    "This schema is not a valid community on this server",
                )
            ex = conn.execute(
                text(
                    "SELECT name FROM public.user_community "
                    "WHERE user_id = :u AND schema_name = :s"
                ),
                {"u": user_id, "s": schema},
            ).fetchone()
            if ex:
                return CommunityCardOut(name=str(ex[0]), schema_name=schema)
            display = schema
            conn.execute(
                text(
                    """
                    INSERT INTO public.user_community (user_id, name, schema_name)
                    VALUES (:u, :n, :s)
                    """
                ),
                {"u": user_id, "n": display, "s": schema},
            )
    return CommunityCardOut(name=display, schema_name=schema)


@router.post("/create", response_model=CommunityCardOut, status_code=201)
def create(user_id: CurrentUserId, body: CommunityCreateIn) -> CommunityCardOut:
    display = (body.name or "").strip() or "community"
    schema = _normalize_schema(body.name)
    with connection() as conn:
        with conn.begin():
            set_search_path_public_only(conn)
            ex = conn.execute(
                text(
                    "SELECT 1 FROM public.user_community "
                    "WHERE user_id = :u AND schema_name = :s"
                ),
                {"u": user_id, "s": schema},
            ).fetchone()
            if ex:
                raise HTTPException(status.HTTP_409_CONFLICT, "Already in this community")
            create_community_schema(conn, schema, include_sample=body.seed_sample)
            conn.execute(
                text(
                    """
                    INSERT INTO public.user_community (user_id, name, schema_name)
                    VALUES (:u, :n, :s)
                    """
                ),
                {"u": user_id, "n": display, "s": schema},
            )
    return CommunityCardOut(name=display, schema_name=schema)


@router.get("/{schema}/access")
def check_access(user_id: CurrentUserId, schema: str) -> dict[str, bool]:
    s = require_safe_schema_name(schema)
    with connection() as conn:
        ok = user_has_bookmark(conn, user_id, s)
    return {"ok": ok}
