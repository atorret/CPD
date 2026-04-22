from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text

from ..db import connection, set_search_path_public_only
from ..deps import CurrentUserId
from ..dto import LoginIn, RegisterIn, TokenOut, UserOut
from ..security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=TokenOut)
def register(body: RegisterIn) -> TokenOut:
    hp = hash_password(body.password)
    with connection() as conn:
        set_search_path_public_only(conn)
        with conn.begin():
            exists = conn.execute(
                text("SELECT id FROM public.app_user WHERE email = :e"),
                {"e": str(body.email).lower().strip()},
            ).fetchone()
            if exists:
                raise HTTPException(
                    status.HTTP_409_CONFLICT, "An account with this email already exists"
                )
            row = conn.execute(
                text(
                    """
                    INSERT INTO public.app_user (email, password_hash)
                    VALUES (:e, :h)
                    RETURNING id, email
                    """
                ),
                {"e": str(body.email).lower().strip(), "h": hp},
            ).fetchone()
    if not row:
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "register failed")
    uid, email = int(row[0]), str(row[1])
    token = create_access_token(sub=email, user_id=uid)
    return TokenOut(access_token=token)


@router.post("/login", response_model=TokenOut)
def login(body: LoginIn) -> TokenOut:
    with connection() as conn:
        set_search_path_public_only(conn)
        row = conn.execute(
            text("SELECT id, email, password_hash FROM public.app_user WHERE email = :e"),
            {"e": str(body.email).lower().strip()},
        ).fetchone()
    if not row or not verify_password(body.password, str(row[2])):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password")
    uid, email = int(row[0]), str(row[1])
    return TokenOut(access_token=create_access_token(sub=email, user_id=uid))


@router.get("/me", response_model=UserOut)
def me(user_id: CurrentUserId) -> UserOut:
    with connection() as conn:
        set_search_path_public_only(conn)
        row = conn.execute(
            text("SELECT id, email FROM public.app_user WHERE id = :i"),
            {"i": user_id},
        ).fetchone()
    if not row:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "user not found")
    return UserOut(id=int(row[0]), email=str(row[1]))
