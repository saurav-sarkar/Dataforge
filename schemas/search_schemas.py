"""
DataForgeAI — Global Search Schemas
Pydantic models for the /search/global endpoint.
"""
from __future__ import annotations

from pydantic import BaseModel, Field
from typing import Optional


class GlobalSearchQuery(BaseModel):
    """Query parameters for global search."""
    q: str = Field(..., min_length=1, max_length=200, description="Search query string")
    limit: int = Field(default=20, ge=1, le=50, description="Maximum results per category")


class SearchResultItem(BaseModel):
    """A single search result item."""
    id: str = Field(..., description="Entity ID (uuid or page slug)")
    category: str = Field(..., description="Category: page | action | project | wave | file | user | role | rule | issue | decision | oracle_config")
    title: str = Field(..., description="Primary display text")
    subtitle: Optional[str] = Field(None, description="Secondary display text")
    icon: Optional[str] = Field(None, description="Lucide icon name hint")
    page: Optional[str] = Field(None, description="Page to navigate to on selection")
    meta: Optional[dict] = Field(None, description="Additional metadata")


class GlobalSearchResponse(BaseModel):
    """Response from global search."""
    query: str
    total: int = Field(..., description="Total results across all categories")
    results: list[SearchResultItem]
