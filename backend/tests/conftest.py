import os

os.environ.setdefault("NETPULSE_DATABASE_URL", "sqlite://")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.database import Base, build_engine, get_session
from app.main import app


@pytest.fixture
def client():
    test_engine = build_engine("sqlite://")
    Base.metadata.create_all(test_engine)
    test_sessions = sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)

    def override_session():
        with test_sessions() as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(test_engine)
    test_engine.dispose()


@pytest.fixture
def session(client):
    override = app.dependency_overrides[get_session]
    generator = override()
    db_session = next(generator)
    try:
        yield db_session
    finally:
        generator.close()
