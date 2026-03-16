---
name: fastapi-crud
description: Generate FastAPI CRUD endpoints following DataForge AI patterns. Use when creating new API resources, models, schemas, services, or endpoints. Triggers on requests like "create endpoint for X", "add API for Y", "new resource Z", or "build CRUD for W".
---

# FastAPI CRUD Generator — DataForge AI Pattern

## Architecture Stack (create in this order)
1. **SQLAlchemy Model** → `src/models/{entity}.py`
2. **Pydantic Schemas** → `schemas/{entity}.py`
3. **Service Layer** → `services/{entity}_service.py`
4. **API Endpoint** → `api/v1/endpoints/{entity}.py`
5. **Router Registration** → `api/v1/router.py`
6. **Model Import** → `src/models/__init__.py`

## 1. SQLAlchemy Model Pattern
```python
import uuid
from sqlalchemy import Column, String, Boolean, Integer, Text, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from src.core.database import Base

class MyEntity(Base):
    __tablename__ = "my_entities"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=func.gen_random_uuid())
    # business columns here
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True, server_default="true")
    
    # audit columns (ALWAYS include these)
    created_by = Column(UUID(as_uuid=True), nullable=True)
    updated_by = Column(UUID(as_uuid=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # relationships
    parent = relationship("ParentEntity", back_populates="children")

    def __repr__(self):
        return f"<MyEntity(id={self.id}, name={self.name})>"
```

## 2. Pydantic Schema Pattern
```python
from pydantic import BaseModel, ConfigDict, Field
from typing import Optional
from uuid import UUID
from datetime import datetime

class MyEntityBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None

class MyEntityCreate(MyEntityBase):
    pass

class MyEntityUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None

class MyEntityResponse(MyEntityBase):
    id: UUID
    is_active: bool
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)

class MyEntityListResponse(BaseModel):
    items: list[MyEntityResponse]
    total: int
    page: int
    size: int
```

## 3. Service Layer Pattern
```python
from uuid import UUID
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status
from src.models.my_entity import MyEntity
from schemas.my_entity import MyEntityCreate, MyEntityUpdate

async def get_all(db: AsyncSession, skip: int = 0, limit: int = 100):
    query = select(MyEntity).offset(skip).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()

async def get_by_id(db: AsyncSession, entity_id: UUID):
    query = select(MyEntity).where(MyEntity.id == entity_id)
    result = await db.execute(query)
    entity = result.scalar_one_or_none()
    if not entity:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Entity not found")
    return entity

async def create(db: AsyncSession, data: MyEntityCreate):
    entity = MyEntity(**data.model_dump())
    db.add(entity)
    await db.commit()
    await db.refresh(entity)
    return entity

async def update(db: AsyncSession, entity_id: UUID, data: MyEntityUpdate):
    entity = await get_by_id(db, entity_id)
    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(entity, field, value)
    await db.commit()
    await db.refresh(entity)
    return entity

async def delete(db: AsyncSession, entity_id: UUID):
    entity = await get_by_id(db, entity_id)
    await db.delete(entity)
    await db.commit()
    return {"detail": "Deleted successfully"}

async def get_count(db: AsyncSession):
    query = select(func.count(MyEntity.id))
    result = await db.execute(query)
    return result.scalar()
```

## 4. API Endpoint Pattern
```python
from uuid import UUID
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from src.core.database import get_platform_db
from schemas.my_entity import MyEntityCreate, MyEntityUpdate, MyEntityResponse, MyEntityListResponse
from services import my_entity_service

router = APIRouter(prefix="/my-entities", tags=["My Entities"])

@router.get("/", response_model=MyEntityListResponse)
async def list_entities(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: AsyncSession = Depends(get_platform_db)
):
    items = await my_entity_service.get_all(db, skip=skip, limit=limit)
    total = await my_entity_service.get_count(db)
    return MyEntityListResponse(items=items, total=total, page=skip // limit + 1, size=limit)

@router.post("/", response_model=MyEntityResponse, status_code=201)
async def create_entity(data: MyEntityCreate, db: AsyncSession = Depends(get_platform_db)):
    return await my_entity_service.create(db, data)

@router.get("/{entity_id}", response_model=MyEntityResponse)
async def get_entity(entity_id: UUID, db: AsyncSession = Depends(get_platform_db)):
    return await my_entity_service.get_by_id(db, entity_id)

@router.put("/{entity_id}", response_model=MyEntityResponse)
async def update_entity(entity_id: UUID, data: MyEntityUpdate, db: AsyncSession = Depends(get_platform_db)):
    return await my_entity_service.update(db, entity_id, data)

@router.delete("/{entity_id}")
async def delete_entity(entity_id: UUID, db: AsyncSession = Depends(get_platform_db)):
    return await my_entity_service.delete(db, entity_id)
```

## 5. Router Registration
Add to `api/v1/router.py`:
```python
from api.v1.endpoints.my_entity import router as my_entity_router
api_router.include_router(my_entity_router)
```

## 6. Model Import
Add to `src/models/__init__.py`:
```python
from src.models.my_entity import MyEntity
```

## Critical Rules
- Platform data (projects, waves, users, rules, configs) → use `get_platform_db`
- Client data (customer records, vendor records) → use `get_client_data_db`
- ALL models use UUID primary keys with `gen_random_uuid()`
- ALWAYS include `created_at` and `updated_at` audit columns
- Use `async/await` throughout — all DB operations are async
- Pydantic v2 with `model_config = ConfigDict(from_attributes=True)`
- All endpoints prefixed with `/api/v1/`
- After creating files, register router and import model
