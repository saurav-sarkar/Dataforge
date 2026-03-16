"""
Reference Lookup Service - Phase 5: Data Transform & Load

Handles lookups against reference tables in the clientdata database.
Reference tables contain mapping data for value translation during transformation.
"""

from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
from collections import OrderedDict

from sqlalchemy import text
from sqlalchemy.orm import Session

import structlog

logger = structlog.get_logger(__name__)


class LookupError(Exception):
    """Custom exception for lookup failures."""

    def __init__(
        self,
        message: str,
        lookup_name: Optional[str] = None,
        lookup_key: Optional[str] = None,
    ):
        super().__init__(message)
        self.message = message
        self.lookup_name = lookup_name
        self.lookup_key = lookup_key


class LookupCache:
    """
    Simple in-memory cache for lookup results.
    Uses LRU eviction with TTL expiration.
    """
    
    def __init__(self, max_size: int = 10000, ttl_seconds: int = 300):
        self.max_size = max_size
        self.ttl_seconds = ttl_seconds
        self._cache: OrderedDict[str, Dict[str, Any]] = OrderedDict()
    
    def _make_key(self, table: str, lookup_key: str, lookup_value: Any) -> str:
        """Create a cache key from lookup parameters."""
        return f"{table}:{lookup_key}:{lookup_value}"
    
    def get(self, table: str, lookup_key: str, lookup_value: Any) -> Optional[Any]:
        """Get a value from cache if it exists and hasn't expired."""
        key = self._make_key(table, lookup_key, lookup_value)
        
        if key not in self._cache:
            return None
        
        entry = self._cache[key]
        
        # Check TTL
        if datetime.utcnow() > entry["expires_at"]:
            del self._cache[key]
            return None
        
        # Move to end (most recently used)
        self._cache.move_to_end(key)
        return entry["value"]
    
    def set(self, table: str, lookup_key: str, lookup_value: Any, result: Any):
        """Store a value in the cache."""
        key = self._make_key(table, lookup_key, lookup_value)
        
        # Evict oldest if at capacity
        while len(self._cache) >= self.max_size:
            self._cache.popitem(last=False)
        
        self._cache[key] = {
            "value": result,
            "expires_at": datetime.utcnow() + timedelta(seconds=self.ttl_seconds)
        }
    
    def clear(self):
        """Clear the entire cache."""
        self._cache.clear()
    
    def clear_table(self, table: str):
        """Clear all cached entries for a specific table."""
        keys_to_remove = [k for k in self._cache.keys() if k.startswith(f"{table}:")]
        for key in keys_to_remove:
            del self._cache[key]


class ReferenceLookupService:
    """
    Service for performing lookups against reference tables.
    
    Reference tables are dynamic tables in the clientdata database
    that contain mapping data (e.g., country codes, business unit mappings).
    
    Features:
    - Configurable caching
    - Bulk lookup support
    - Default value handling
    - Null handling options
    """
    
    def __init__(
        self, 
        platform_db: Session,
        clientdata_db: Session,
        cache_enabled: bool = True,
        cache_max_size: int = 10000,
        cache_ttl_seconds: int = 300
    ):
        """
        Initialize the lookup service.
        
        Args:
            platform_db: Platform database session (for reference table metadata)
            clientdata_db: Client data database session (for actual lookups)
            cache_enabled: Whether to cache lookup results
            cache_max_size: Maximum number of cached entries
            cache_ttl_seconds: Cache entry TTL in seconds
        """
        self.platform_db = platform_db
        self.clientdata_db = clientdata_db
        self.cache_enabled = cache_enabled
        self._cache = LookupCache(cache_max_size, cache_ttl_seconds) if cache_enabled else None
    
    def lookup(
        self,
        table_name: str,
        lookup_key: str,
        lookup_value: Any,
        return_field: Optional[str] = None,
        default_value: Any = None,
        case_sensitive: bool = True
    ) -> Any:
        """
        Perform a single lookup against a reference table.
        
        Args:
            table_name: Name of the reference table in clientdata
            lookup_key: Column name to search by
            lookup_value: Value to search for
            return_field: Column to return (if None, returns entire row as dict)
            default_value: Value to return if no match found
            case_sensitive: Whether to perform case-sensitive matching
        
        Returns:
            The looked up value, or default_value if not found
        """
        if lookup_value is None:
            return default_value
        
        # Check cache first
        if self._cache:
            cached = self._cache.get(table_name, lookup_key, lookup_value)
            if cached is not None:
                if return_field and isinstance(cached, dict):
                    return cached.get(return_field, default_value)
                return cached
        
        # Build query
        if case_sensitive:
            where_clause = f'"{lookup_key}" = :lookup_value'
        else:
            where_clause = f'LOWER("{lookup_key}") = LOWER(:lookup_value)'
        
        if return_field:
            query = f'SELECT "{return_field}" FROM "{table_name}" WHERE {where_clause} LIMIT 1'
        else:
            query = f'SELECT * FROM "{table_name}" WHERE {where_clause} LIMIT 1'
        
        try:
            result = self.clientdata_db.execute(
                text(query),
                {"lookup_value": str(lookup_value)}
            )
            row = result.fetchone()
            
            if row is None:
                return default_value
            
            if return_field:
                value = row[0]
            else:
                # Return as dict
                value = dict(zip(result.keys(), row))
            
            # Cache the result
            if self._cache:
                self._cache.set(table_name, lookup_key, lookup_value, value)
            
            return value
            
        except Exception as e:
            logger.error(
                "Lookup failed",
                table=table_name,
                key=lookup_key,
                value=lookup_value,
                error=str(e)
            )
            raise LookupError(
                message=f"Lookup failed in {table_name}: {str(e)}",
                lookup_name=table_name,
                lookup_key=lookup_key,
            )
    
    def bulk_lookup(
        self,
        table_name: str,
        lookup_key: str,
        lookup_values: List[Any],
        return_field: Optional[str] = None,
        default_value: Any = None,
        case_sensitive: bool = True
    ) -> Dict[Any, Any]:
        """
        Perform bulk lookups for multiple values.
        
        Args:
            table_name: Name of the reference table
            lookup_key: Column name to search by
            lookup_values: List of values to look up
            return_field: Column to return
            default_value: Default value for missing lookups
            case_sensitive: Whether to perform case-sensitive matching
        
        Returns:
            Dictionary mapping input values to looked-up results
        """
        if not lookup_values:
            return {}
        
        results = {}
        uncached_values = []
        
        # Check cache first
        for value in lookup_values:
            if value is None:
                results[value] = default_value
                continue
                
            if self._cache:
                cached = self._cache.get(table_name, lookup_key, value)
                if cached is not None:
                    if return_field and isinstance(cached, dict):
                        results[value] = cached.get(return_field, default_value)
                    else:
                        results[value] = cached
                    continue
            
            uncached_values.append(value)
        
        # Fetch uncached values in bulk
        if uncached_values:
            # Build bulk query with parameterized bind params (no SQL injection)
            param_names = [f"v_{i}" for i in range(len(uncached_values))]
            placeholders = ", ".join([f":{p}" for p in param_names])
            bind_params = {p: str(v) for p, v in zip(param_names, uncached_values)}

            if case_sensitive:
                where_clause = f'"{lookup_key}" IN ({placeholders})'
            else:
                lower_placeholders = ", ".join([f"LOWER(:{p})" for p in param_names])
                where_clause = f'LOWER("{lookup_key}") IN ({lower_placeholders})'

            if return_field:
                query = f'SELECT "{lookup_key}", "{return_field}" FROM "{table_name}" WHERE {where_clause}'
            else:
                query = f'SELECT * FROM "{table_name}" WHERE {where_clause}'

            try:
                result = self.clientdata_db.execute(text(query), bind_params)
                rows = result.fetchall()
                columns = result.keys()
                
                # Index results by lookup key
                for row in rows:
                    row_dict = dict(zip(columns, row))
                    key_value = row_dict[lookup_key]
                    
                    if return_field:
                        value = row_dict[return_field]
                    else:
                        value = row_dict
                    
                    results[key_value] = value
                    
                    # Cache the result
                    if self._cache:
                        self._cache.set(table_name, lookup_key, key_value, row_dict)
                
                # Fill in defaults for missing values
                for value in uncached_values:
                    if value not in results:
                        results[value] = default_value
                        
            except Exception as e:
                logger.error(
                    "Bulk lookup failed",
                    table=table_name,
                    key=lookup_key,
                    count=len(uncached_values),
                    error=str(e)
                )
                # Fill with defaults on error
                for value in uncached_values:
                    if value not in results:
                        results[value] = default_value
        
        return results
    
    def exists(
        self,
        table_name: str,
        lookup_key: str,
        lookup_value: Any,
        case_sensitive: bool = True
    ) -> bool:
        """
        Check if a value exists in a reference table.
        
        Args:
            table_name: Name of the reference table
            lookup_key: Column name to search by
            lookup_value: Value to check
            case_sensitive: Whether to perform case-sensitive matching
        
        Returns:
            True if the value exists, False otherwise
        """
        if lookup_value is None:
            return False
        
        if case_sensitive:
            where_clause = f'"{lookup_key}" = :lookup_value'
        else:
            where_clause = f'LOWER("{lookup_key}") = LOWER(:lookup_value)'
        
        query = f'SELECT 1 FROM "{table_name}" WHERE {where_clause} LIMIT 1'
        
        try:
            result = self.clientdata_db.execute(
                text(query),
                {"lookup_value": str(lookup_value)}
            )
            return result.fetchone() is not None
        except Exception as e:
            logger.error(
                "Existence check failed",
                table=table_name,
                key=lookup_key,
                value=lookup_value,
                error=str(e)
            )
            return False
    
    def get_all_values(
        self,
        table_name: str,
        column_name: str,
        distinct: bool = True
    ) -> List[Any]:
        """
        Get all values from a column in a reference table.
        
        Useful for validation or dropdown population.
        
        Args:
            table_name: Name of the reference table
            column_name: Column to retrieve
            distinct: Whether to return only unique values
        
        Returns:
            List of values from the column
        """
        distinct_clause = "DISTINCT " if distinct else ""
        query = f'SELECT {distinct_clause}"{column_name}" FROM "{table_name}" ORDER BY "{column_name}"'
        
        try:
            result = self.clientdata_db.execute(text(query))
            return [row[0] for row in result.fetchall()]
        except Exception as e:
            logger.error(
                "Get all values failed",
                table=table_name,
                column=column_name,
                error=str(e)
            )
            raise LookupError(
                message=f"Failed to get values from {table_name}.{column_name}: {str(e)}",
                lookup_name=table_name,
                lookup_key=column_name,
            )
    
    def clear_cache(self, table_name: Optional[str] = None):
        """
        Clear the lookup cache.
        
        Args:
            table_name: If provided, clear only cache for this table.
                       If None, clear entire cache.
        """
        if not self._cache:
            return
        
        if table_name:
            self._cache.clear_table(table_name)
        else:
            self._cache.clear()
        
        logger.info(
            "Cache cleared",
            table=table_name or "all"
        )
