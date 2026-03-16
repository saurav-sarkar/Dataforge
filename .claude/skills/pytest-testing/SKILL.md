---
name: pytest-testing
description: Write pytest tests for DataForge AI backend. Use when creating unit tests, integration tests, e2e tests, or test fixtures. Triggers on "write test", "add test", "test coverage", "unit test", "integration test", or "test the endpoint".
---

# Pytest Testing — DataForge AI

## Test Structure
```
tests/
├── unit/              # Test individual functions/services in isolation
├── integration/       # Test service + DB interactions
├── e2e/               # Full API endpoint tests + PowerShell scripts
├── conftest.py        # Shared fixtures
└── factories.py       # Test data factories (optional)
```

## Running Tests
```bash
# Inside Docker
docker exec -it df-dasm-api python -m pytest tests/ -v
docker exec -it df-dasm-api python -m pytest tests/unit/ -v
docker exec -it df-dasm-api python -m pytest tests/unit/test_my_service.py -v
docker exec -it df-dasm-api python -m pytest tests/unit/test_my_service.py::test_create -v
docker exec -it df-dasm-api python -m pytest tests/ -v --tb=short -q

# With coverage
docker exec -it df-dasm-api python -m pytest tests/ --cov=src --cov=services --cov-report=term-missing
```

## Conftest Fixtures
```python
# tests/conftest.py
import pytest
import asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from src.core.database import Base, get_platform_db
from main import app  # or wherever your FastAPI app is created

# Use the test database
TEST_DATABASE_URL = "postgresql+asyncpg://dataforge:password@localhost:5432/dataforge_test"

@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture(scope="session")
async def engine():
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()

@pytest.fixture
async def db_session(engine):
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        yield session
        await session.rollback()

@pytest.fixture
async def client(db_session):
    async def override_db():
        yield db_session
    app.dependency_overrides[get_platform_db] = override_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()

@pytest.fixture
def auth_headers():
    """Generate a test JWT token"""
    from src.core.security import create_access_token
    token = create_access_token(data={"sub": "test-user-id", "username": "testadmin"})
    return {"Authorization": f"Bearer {token}"}
```

## Unit Test Pattern (Service Layer)
```python
# tests/unit/test_my_entity_service.py
import pytest
from uuid import uuid4
from services.my_entity_service import create, get_by_id, get_all, update, delete
from schemas.my_entity import MyEntityCreate, MyEntityUpdate

@pytest.mark.asyncio
async def test_create_entity(db_session):
    data = MyEntityCreate(name="Test Entity", description="Test description")
    result = await create(db_session, data)
    assert result.id is not None
    assert result.name == "Test Entity"
    assert result.is_active is True

@pytest.mark.asyncio
async def test_get_entity_not_found(db_session):
    from fastapi import HTTPException
    with pytest.raises(HTTPException) as exc_info:
        await get_by_id(db_session, uuid4())
    assert exc_info.value.status_code == 404

@pytest.mark.asyncio
async def test_update_entity(db_session):
    entity = await create(db_session, MyEntityCreate(name="Original"))
    updated = await update(db_session, entity.id, MyEntityUpdate(name="Updated"))
    assert updated.name == "Updated"

@pytest.mark.asyncio
async def test_delete_entity(db_session):
    entity = await create(db_session, MyEntityCreate(name="To Delete"))
    result = await delete(db_session, entity.id)
    assert "Deleted" in result["detail"]
```

## Integration Test Pattern (API Endpoint)
```python
# tests/integration/test_my_entity_api.py
import pytest

@pytest.mark.asyncio
async def test_create_entity_endpoint(client, auth_headers):
    response = await client.post(
        "/api/v1/my-entities/",
        json={"name": "API Test", "description": "Via API"},
        headers=auth_headers,
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "API Test"
    assert "id" in data

@pytest.mark.asyncio
async def test_list_entities_endpoint(client, auth_headers):
    response = await client.get("/api/v1/my-entities/", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data

@pytest.mark.asyncio
async def test_unauthorized_access(client):
    response = await client.get("/api/v1/my-entities/")
    assert response.status_code == 401
```

## Conventions
- All async tests use `@pytest.mark.asyncio` decorator
- Test function names: `test_<action>_<entity>_<condition>`
- Each test should be independent — use fixtures for setup, rollback for cleanup
- Test both happy paths and error cases (404, 400, 401, 409)
- For E2E tests that run against live Docker stack, use PowerShell scripts in `tests/e2e/`
