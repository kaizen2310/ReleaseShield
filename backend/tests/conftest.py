"""
conftest.py – shared pytest configuration for ReleaseShield test suite.
Provides event loop fixture for pytest-asyncio and isolates tests onto a
temporary SQLite database so runs never pollute the user's app/releaseshield.db.
"""
import asyncio
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import app.db.database as db_mod
import app.models  # noqa: F401
from app.services import approval_service
from app.api.routes import releases as releases_route


@pytest.fixture(scope="function")
def event_loop_policy():
    """Use default event loop policy for all async tests."""
    return asyncio.DefaultEventLoopPolicy()


@pytest.fixture(scope="session", autouse=True)
def isolated_test_db(tmp_path_factory):
    """Redirect SQLAlchemy SessionLocal/engine to a fresh temp SQLite DB for tests."""
    db_file = tmp_path_factory.mktemp("test_db") / "test_releaseshield.db"
    test_engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

    db_mod.Base.metadata.create_all(bind=test_engine)

    # Patch SessionLocal everywhere it was imported by value
    import app.agents.multi_agent_orchestrator as mao_mod
    import app.agents.git_agent.nodes as git_nodes_mod

    orig_engine = db_mod.engine
    orig_session = db_mod.SessionLocal
    db_mod.engine = test_engine
    db_mod.SessionLocal = TestingSessionLocal
    approval_service.SessionLocal = TestingSessionLocal
    releases_route.SessionLocal = TestingSessionLocal
    mao_mod.SessionLocal = TestingSessionLocal
    git_nodes_mod.SessionLocal = TestingSessionLocal

    yield TestingSessionLocal

    db_mod.engine = orig_engine
    db_mod.SessionLocal = orig_session
    approval_service.SessionLocal = orig_session
    releases_route.SessionLocal = orig_session
    mao_mod.SessionLocal = orig_session
    git_nodes_mod.SessionLocal = orig_session
    test_engine.dispose()
