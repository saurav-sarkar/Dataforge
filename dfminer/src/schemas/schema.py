"""
DFMiner — Schema Browser Schemas
Pydantic models for live Oracle schema introspection.
"""
from pydantic import BaseModel, ConfigDict


class SchemaTableInfo(BaseModel):
    """A table or view from Oracle Fusion."""
    model_config = ConfigDict(from_attributes=True)

    table_name: str
    table_type: str = "TABLE"  # TABLE or VIEW
    num_rows: int | None = None
    module: str | None = None  # Detected Fusion module (AP, GL, PO, etc.)


class SchemaColumnInfo(BaseModel):
    """Column metadata from all_tab_columns."""
    model_config = ConfigDict(from_attributes=True)

    column_name: str
    data_type: str
    data_length: int | None = None
    data_precision: int | None = None
    data_scale: int | None = None
    nullable: str = "Y"  # Y or N
    column_id: int | None = None


class SchemaTablesResponse(BaseModel):
    """Response for table/view listing."""
    tables: list[SchemaTableInfo]
    total: int
    cached: bool = False
    cache_age_seconds: int | None = None


class SchemaColumnsResponse(BaseModel):
    """Response for column listing of a specific table."""
    table_name: str
    columns: list[SchemaColumnInfo]
    total: int
    cached: bool = False


class SchemaIndexInfo(BaseModel):
    """Index metadata from ALL_INDEXES + ALL_IND_COLUMNS."""
    model_config = ConfigDict(from_attributes=True)

    index_name: str
    index_type: str = "NORMAL"  # NORMAL, BITMAP, FUNCTION-BASED, etc.
    uniqueness: str = "NONUNIQUE"  # UNIQUE or NONUNIQUE
    columns: list[str] = []  # Column names in position order


class SchemaIndexResponse(BaseModel):
    """Response for index listing of a specific table."""
    table_name: str
    indexes: list[SchemaIndexInfo]
    total: int
    cached: bool = False


class SchemaPackageInfo(BaseModel):
    """Package/procedure/function metadata from ALL_OBJECTS."""
    model_config = ConfigDict(from_attributes=True)

    object_name: str
    object_type: str  # PACKAGE, PROCEDURE, FUNCTION
    status: str = "VALID"  # VALID or INVALID


class SchemaPackagesResponse(BaseModel):
    """Response for package/procedure/function listing."""
    objects: list[SchemaPackageInfo]
    total: int
    cached: bool = False
    cache_age_seconds: int | None = None


class AutocompleteItem(BaseModel):
    """Single autocomplete suggestion."""
    label: str           # Display text (e.g. "HZ_PARTIES")
    kind: str            # "table", "view", "column", "keyword"
    detail: str = ""     # Extra info (e.g. "TABLE · AR · 50K rows")
    insert_text: str = ""  # What to insert (defaults to label)


class AutocompleteResponse(BaseModel):
    """Response for autocomplete endpoint."""
    items: list[AutocompleteItem]
    total: int
