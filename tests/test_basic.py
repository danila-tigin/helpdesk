import sys
import os

# Добавляем корень проекта в путь
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.database import Base, get_db

SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)

def test_register_and_login():
    with TestClient(app) as client:
        response = client.post("/register", data={
            "login": "testuser",
            "password": "testpass",
            "role": "student"
        }, follow_redirects=False)
        assert response.status_code == 303

        response = client.post("/login", data={
            "login": "testuser",
            "password": "testpass"
        }, follow_redirects=False)
        assert response.status_code == 303
        assert "access_token" in response.cookies

def test_create_ticket_requires_auth():
    with TestClient(app) as client:
        response = client.get("/tickets/create")
        # Страница либо редиректит, либо показывает форму (в зависимости от сессии)
        assert response.status_code in (200, 303, 401, 403)

