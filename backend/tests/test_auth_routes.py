"""Signup/signin endpoints against an in-memory SQLite database."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.postgres import Base, get_db
from app.routes.auth import router


@pytest.fixture()
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    engine.dispose()


CREDS = {"email": "user@example.com", "password": "correct-horse"}


def test_signup_creates_account(client):
    res = client.post("/api/auth/signup", json=CREDS)
    assert res.status_code == 201
    assert res.json()["email"] == CREDS["email"]


def test_duplicate_signup_returns_conflict(client):
    client.post("/api/auth/signup", json=CREDS)
    res = client.post("/api/auth/signup", json=CREDS)
    assert res.status_code == 409


def test_signup_rejects_invalid_email(client):
    res = client.post(
        "/api/auth/signup", json={"email": "not-an-email", "password": "x"}
    )
    assert res.status_code == 422


def test_signin_returns_bearer_token(client):
    client.post("/api/auth/signup", json=CREDS)
    res = client.post("/api/auth/signin", json=CREDS)
    assert res.status_code == 200
    body = res.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]


def test_signin_wrong_password_is_unauthorized(client):
    client.post("/api/auth/signup", json=CREDS)
    res = client.post(
        "/api/auth/signin", json={**CREDS, "password": "wrong-password"}
    )
    assert res.status_code == 401


def test_signin_unknown_user_is_unauthorized(client):
    res = client.post("/api/auth/signin", json=CREDS)
    assert res.status_code == 401
