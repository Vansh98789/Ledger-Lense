from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from app import auth


def _creds(token: str) -> HTTPAuthorizationCredentials:
    return HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)


def test_password_hash_verifies_and_is_salted():
    h1 = auth.hash_password("s3cret-pass")
    h2 = auth.hash_password("s3cret-pass")
    assert h1 != h2
    assert h1 != "s3cret-pass"
    assert auth.verify_password("s3cret-pass", h1)
    assert not auth.verify_password("wrong-pass", h1)


def test_token_round_trip_returns_user_id():
    token = auth.create_access_token("user-123")
    assert auth.get_current_user(_creds(token)) == "user-123"


def test_token_has_expiry_in_the_future():
    token = auth.create_access_token("user-123")
    payload = jwt.decode(token, auth.JWT_SECRET, algorithms=[auth.JWT_ALGORITHM])
    assert payload["exp"] > datetime.now(timezone.utc).timestamp()


def test_expired_token_is_rejected():
    now = datetime.now(timezone.utc)
    token = jwt.encode(
        {"sub": "u", "iat": now - timedelta(hours=2), "exp": now - timedelta(hours=1)},
        auth.JWT_SECRET,
        algorithm=auth.JWT_ALGORITHM,
    )
    with pytest.raises(HTTPException) as exc:
        auth.get_current_user(_creds(token))
    assert exc.value.status_code == 401


def test_token_signed_with_other_secret_is_rejected():
    token = jwt.encode(
        {"sub": "u", "exp": datetime.now(timezone.utc) + timedelta(hours=1)},
        "a-completely-different-secret-of-32-chars!!",
        algorithm=auth.JWT_ALGORITHM,
    )
    with pytest.raises(HTTPException) as exc:
        auth.get_current_user(_creds(token))
    assert exc.value.status_code == 401


def test_token_without_subject_is_rejected():
    token = jwt.encode(
        {"exp": datetime.now(timezone.utc) + timedelta(hours=1)},
        auth.JWT_SECRET,
        algorithm=auth.JWT_ALGORITHM,
    )
    with pytest.raises(HTTPException) as exc:
        auth.get_current_user(_creds(token))
    assert exc.value.status_code == 401


def test_garbage_token_is_rejected():
    with pytest.raises(HTTPException) as exc:
        auth.get_current_user(_creds("not-a-jwt"))
    assert exc.value.status_code == 401
