# DataForge AI - DASM Materialization Worker Implementation

## Table of Contents
1. [Overview](#overview)
2. [Worker Architecture](#worker-architecture)
3. [Core Algorithms](#core-algorithms)
4. [Operation Implementations](#operation-implementations)
5. [Error Handling](#error-handling)
6. [Performance Optimization](#performance-optimization)

---

## Overview

The Materialization Worker is the core processing engine of DASM. It takes a Transform Set (ordered list of operations) and executes them against a parent dataset version to create a new, immutable child version.

### Key Responsibilities
- Execute transform operations in sequence
- Apply cell overrides
- Compute column schema evolution
- Generate profiling statistics
- Run readiness checks
- Maintain complete audit trail

### Processing Model
- **Asynchronous**: Long-running operations executed in background worker
- **Chunked**: Large datasets processed in configurable chunks (default 10,000 rows)
- **Transactional**: All-or-nothing commitment to database
- **Resumable**: Ability to recover from failures

---

## Worker Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Materialization Worker                   │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐  │
│  │ Orchestrator │───▶│ Op Executor  │───▶│ Row Processor│  │
│  └──────────────┘    └──────────────┘    └──────────────┘  │
│         │                    │                    │         │
│         ▼                    ▼                    ▼         │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐  │
│  │Schema Builder│    │ Profiler     │    │ Validator    │  │
│  └──────────────┘    └──────────────┘    └──────────────┘  │
│                                                              │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
                 ┌────────────────────┐
                 │  PostgreSQL DB     │
                 │  - Platform DB     │
                 │  - Client Data DB  │
                 └────────────────────┘
```

---

## Core Algorithms

### 1. Main Materialization Flow

```python
"""
Main entry point for materializing a transform set into a new dataset version.
"""

def materialize_transform_set(transform_set_id: UUID) -> UUID:
    """
    Materialize transform set into new dataset version.
    
    Args:
        transform_set_id: ID of transform set to execute
    
    Returns:
        version_id: ID of newly created dataset version
    
    Raises:
        MaterializationError: If materialization fails
    """
    
    # 1. LOAD CONTEXT
    transform_set = load_transform_set(transform_set_id)
    parent_version = load_dataset_version(transform_set.parent_version_id)
    dataset = load_dataset(transform_set.dataset_id)
    operations = load_operations(transform_set_id, order_by='step_order')
    
    # Validate transform set is ready
    if not validate_transform_set(transform_set, operations):
        raise MaterializationError("Transform set validation failed")
    
    # 2. CREATE NEW VERSION (DRAFT)
    new_version = create_version_entity(
        dataset_id=dataset.dataset_id,
        parent_version_id=parent_version.version_id,
        version_number=parent_version.version_number + 1,
        status='DRAFT',
        transform_set_id=transform_set_id
    )
    
    try:
        # 3. INITIALIZE SCHEMA (copy from parent)
        parent_schema = load_version_columns(parent_version.version_id)
        working_schema = initialize_schema(parent_schema, new_version.version_id)
        
        # 4. PROCESS DATA IN CHUNKS
        total_rows = parent_version.record_count
        chunk_size = get_chunk_size()  # Default: 10000
        processed_rows = 0
        
        for chunk_start in range(0, total_rows, chunk_size):
            # Load chunk from parent version
            parent_rows = load_rows_chunk(
                version_id=parent_version.version_id,
                offset=chunk_start,
                limit=chunk_size
            )
            
            # Apply operations to chunk
            transformed_rows = apply_operations_to_chunk(
                rows=parent_rows,
                operations=operations,
                schema=working_schema,
                new_version_id=new_version.version_id
            )
            
            # Write transformed chunk to new version
            write_rows_chunk(
                version_id=new_version.version_id,
                rows=transformed_rows
            )
            
            processed_rows += len(transformed_rows)
            update_job_progress(transform_set_id, processed_rows, total_rows)
        
        # 5. APPLY CELL OVERRIDES (if any)
        cell_overrides = load_cell_overrides(parent_version.version_id)
        if cell_overrides:
            apply_cell_overrides_to_version(
                version_id=new_version.version_id,
                overrides=cell_overrides,
                schema=working_schema
            )
        
        # 6. FINALIZE SCHEMA (persist evolved schema)
        finalize_schema(new_version.version_id, working_schema)
        
        # 7. COMPUTE PROFILES
        profile_summary = compute_version_profile(new_version.version_id, working_schema)
        
        # 8. RUN READINESS CHECKS
        readiness_results = run_readiness_checks(
            version_id=new_version.version_id,
            schema=working_schema,
            profile=profile_summary
        )
        
        # 9. UPDATE VERSION STATUS
        if all_checks_passed(readiness_results):
            mark_version_ready(new_version.version_id)
        else:
            mark_version_draft_with_issues(new_version.version_id, readiness_results)
        
        # 10. UPDATE METADATA
        update_version_metadata(
            version_id=new_version.version_id,
            record_count=processed_rows,
            profile_summary=profile_summary
        )
        
        # 11. CREATE AUDIT TRAIL
        create_audit_entry(
            version_id=new_version.version_id,
            transform_set_id=transform_set_id,
            operations_applied=len(operations),
            rows_processed=processed_rows
        )
        
        # Commit transaction
        commit_transaction()
        
        return new_version.version_id
        
    except Exception as e:
        # Rollback on any error
        rollback_transaction()
        mark_version_failed(new_version.version_id, str(e))
        raise MaterializationError(f"Materialization failed: {str(e)}") from e
```

---

### 2. Apply Operations to Chunk

```python
def apply_operations_to_chunk(
    rows: List[Dict],
    operations: List[Operation],
    schema: Schema,
    new_version_id: UUID
) -> List[Dict]:
    """
    Apply all operations to a chunk of rows.
    
    Operations are applied sequentially. Each operation transforms the
    chunk based on its scope (DATASET, FILTERED, ROWS).
    
    Args:
        rows: Chunk of rows from parent version
        operations: Ordered list of operations to apply
        schema: Current working schema (evolves as operations are applied)
        new_version_id: ID of version being created
    
    Returns:
        transformed_rows: Chunk after all operations applied
    """
    
    transformed_rows = rows.copy()
    
    for operation in operations:
        try:
            # Determine which rows to process based on scope
            rows_to_process = get_rows_in_scope(
                rows=transformed_rows,
                scope=operation.scope,
                row_filter=operation.row_filter,
                row_selector=operation.row_selector
            )
            
            # Apply operation based on type
            operation_result = execute_operation(
                operation=operation,
                rows=rows_to_process,
                all_rows=transformed_rows,  # Needed for row-specific ops
                schema=schema
            )
            
            # Update rows with operation result
            transformed_rows = merge_operation_result(
                original_rows=transformed_rows,
                operation_result=operation_result,
                rows_processed=rows_to_process
            )
            
            # Update schema if operation changes structure
            if operation.changes_schema():
                schema = update_schema_for_operation(schema, operation)
            
        except OperationError as e:
            # Log error and potentially continue or fail
            log_operation_error(operation, e)
            if operation.is_critical:
                raise MaterializationError(
                    f"Critical operation failed: {operation.op_type}"
                ) from e
    
    return transformed_rows
```

---

### 3. Get Rows in Scope

```python
def get_rows_in_scope(
    rows: List[Dict],
    scope: str,
    row_filter: Optional[Dict],
    row_selector: Optional[Dict]
) -> List[int]:
    """
    Determine which row indices should be processed based on scope.
    
    Args:
        rows: All rows in chunk
        scope: DATASET | FILTERED | ROWS
        row_filter: Filter criteria for FILTERED scope
        row_selector: Row selection for ROWS scope
    
    Returns:
        indices: List of row indices to process
    """
    
    if scope == 'DATASET':
        # Apply to all rows
        return list(range(len(rows)))
    
    elif scope == 'FILTERED':
        # Apply filter condition
        return [
            idx for idx, row in enumerate(rows)
            if evaluate_row_filter(row, row_filter)
        ]
    
    elif scope == 'ROWS':
        # Apply to specific rows
        if 'row_numbers' in row_selector:
            # Convert row numbers to indices in this chunk
            row_numbers = set(row_selector['row_numbers'])
            return [
                idx for idx, row in enumerate(rows)
                if row.get('row_number') in row_numbers
            ]
        elif 'row_ids' in row_selector:
            # Match by row ID
            row_ids = set(row_selector['row_ids'])
            return [
                idx for idx, row in enumerate(rows)
                if row.get('row_id') in row_ids
            ]
    
    return []


def evaluate_row_filter(row: Dict, row_filter: Dict) -> bool:
    """
    Evaluate whether a row matches the filter criteria.
    
    Filter format:
    {
        "column": "state_code",
        "operator": "matches_pattern",
        "value": "^\\d+$"
    }
    
    Supported operators:
    - equals, not_equals
    - is_null, is_not_null
    - matches_pattern, not_matches_pattern
    - contains, not_contains
    - greater_than, less_than
    - in_list, not_in_list
    """
    
    column = row_filter.get('column')
    operator = row_filter.get('operator')
    value = row_filter.get('value')
    
    # Get actual value from row data
    row_value = row.get('data', {}).get(column)
    
    if operator == 'equals':
        return row_value == value
    
    elif operator == 'not_equals':
        return row_value != value
    
    elif operator == 'is_null':
        return row_value is None or row_value == ''
    
    elif operator == 'is_not_null':
        return row_value is not None and row_value != ''
    
    elif operator == 'matches_pattern':
        import re
        if row_value is None:
            return False
        return bool(re.match(value, str(row_value)))
    
    elif operator == 'not_matches_pattern':
        import re
        if row_value is None:
            return True
        return not bool(re.match(value, str(row_value)))
    
    elif operator == 'contains':
        if row_value is None:
            return False
        return value in str(row_value)
    
    elif operator == 'in_list':
        return row_value in value  # value is a list
    
    elif operator == 'greater_than':
        try:
            return float(row_value) > float(value)
        except (ValueError, TypeError):
            return False
    
    elif operator == 'less_than':
        try:
            return float(row_value) < float(value)
        except (ValueError, TypeError):
            return False
    
    return False
```

---

## Operation Implementations

### 1. RENAME_COLUMN

```python
def execute_rename_column(
    operation: Operation,
    rows: List[Dict],
    schema: Schema
) -> OperationResult:
    """
    Rename a column by changing its logical_column_key and display_name.
    
    Operation parameters:
    {
        "input_columns": ["old_name"],
        "output_columns": ["new_name"],
        "parameters": {
            "display_name": "New Display Name"
        }
    }
    """
    
    old_key = operation.input_columns[0]
    new_key = operation.output_columns[0]
    display_name = operation.parameters.get('display_name', new_key)
    
    # Validate
    if not schema.has_column(old_key):
        raise OperationError(f"Column {old_key} not found in schema")
    
    if schema.has_column(new_key) and old_key != new_key:
        raise OperationError(f"Column {new_key} already exists")
    
    # Update each row's data dictionary
    transformed_rows = []
    for row in rows:
        data = row['data'].copy()
        if old_key in data:
            data[new_key] = data.pop(old_key)
        
        transformed_rows.append({
            **row,
            'data': data
        })
    
    # Schema change
    schema_changes = {
        'renamed': {
            'from': old_key,
            'to': new_key,
            'display_name': display_name
        }
    }
    
    return OperationResult(
        rows=transformed_rows,
        schema_changes=schema_changes,
        stats={'rows_affected': len(rows)}
    )
```

---

### 2. SPLIT_COLUMN

```python
def execute_split_column(
    operation: Operation,
    rows: List[Dict],
    schema: Schema
) -> OperationResult:
    """
    Split a column into multiple columns based on strategy.
    
    Operation parameters:
    {
        "input_columns": ["full_name"],
        "output_columns": ["first_name", "last_name"],
        "parameters": {
            "strategy": "delimiter",  # or "regex", "position"
            "delimiter": " ",
            "strict": false  # if true, fail if split doesn't produce expected parts
        }
    }
    
    Strategies:
    - delimiter: Split on delimiter (e.g., " ", ",", "|")
    - regex: Split using regex pattern with capture groups
    - position: Split at fixed character positions
    """
    
    source_column = operation.input_columns[0]
    target_columns = operation.output_columns
    strategy = operation.parameters.get('strategy', 'delimiter')
    strict = operation.parameters.get('strict', False)
    
    # Validate
    if not schema.has_column(source_column):
        raise OperationError(f"Column {source_column} not found")
    
    # Track statistics
    stats = {
        'total_rows': len(rows),
        'successful_splits': 0,
        'failed_splits': 0,
        'null_values': 0
    }
    
    transformed_rows = []
    
    for row in rows:
        data = row['data'].copy()
        source_value = data.get(source_column)
        
        # Handle null/empty
        if source_value is None or source_value == '':
            stats['null_values'] += 1
            # Set all target columns to None
            for target_col in target_columns:
                data[target_col] = None
            transformed_rows.append({**row, 'data': data})
            continue
        
        # Perform split based on strategy
        try:
            parts = perform_split(source_value, strategy, operation.parameters)
            
            # Validate part count
            if strict and len(parts) != len(target_columns):
                raise SplitError(
                    f"Expected {len(target_columns)} parts, got {len(parts)}"
                )
            
            # Assign parts to target columns
            for idx, target_col in enumerate(target_columns):
                if idx < len(parts):
                    data[target_col] = parts[idx].strip() if parts[idx] else None
                else:
                    data[target_col] = None
            
            stats['successful_splits'] += 1
            
        except SplitError as e:
            stats['failed_splits'] += 1
            
            if strict:
                # In strict mode, fail the operation
                raise OperationError(f"Split failed on row {row['row_number']}: {e}")
            else:
                # In non-strict mode, set columns to None and continue
                for target_col in target_columns:
                    data[target_col] = None
        
        transformed_rows.append({**row, 'data': data})
    
    # Schema changes: add new columns, optionally deactivate source
    schema_changes = {
        'added': [
            {
                'logical_column_key': col,
                'source_column': source_column,
                'split_index': idx
            }
            for idx, col in enumerate(target_columns)
        ],
        'deactivated': [source_column]  # Mark original as inactive
    }
    
    return OperationResult(
        rows=transformed_rows,
        schema_changes=schema_changes,
        stats=stats
    )


def perform_split(value: str, strategy: str, parameters: Dict) -> List[str]:
    """Execute split based on strategy."""
    
    if strategy == 'delimiter':
        delimiter = parameters.get('delimiter', ' ')
        max_splits = parameters.get('max_splits', -1)
        return value.split(delimiter, max_splits)
    
    elif strategy == 'regex':
        import re
        pattern = parameters.get('pattern')
        match = re.search(pattern, value)
        if match:
            return list(match.groups())
        else:
            raise SplitError(f"Regex pattern did not match: {pattern}")
    
    elif strategy == 'position':
        positions = parameters.get('positions', [])
        parts = []
        start = 0
        for pos in positions:
            parts.append(value[start:pos])
            start = pos
        parts.append(value[start:])  # Remainder
        return parts
    
    else:
        raise SplitError(f"Unknown split strategy: {strategy}")
```

---

### 3. MERGE_COLUMNS

```python
def execute_merge_columns(
    operation: Operation,
    rows: List[Dict],
    schema: Schema
) -> OperationResult:
    """
    Merge multiple columns into one with a delimiter.
    
    Operation parameters:
    {
        "input_columns": ["first_name", "last_name"],
        "output_columns": ["full_name"],
        "parameters": {
            "delimiter": " ",
            "skip_empty": true  # Don't include empty values
        }
    }
    """
    
    source_columns = operation.input_columns
    target_column = operation.output_columns[0]
    delimiter = operation.parameters.get('delimiter', ' ')
    skip_empty = operation.parameters.get('skip_empty', True)
    
    # Validate
    for col in source_columns:
        if not schema.has_column(col):
            raise OperationError(f"Column {col} not found")
    
    transformed_rows = []
    stats = {'rows_merged': 0, 'all_null_rows': 0}
    
    for row in rows:
        data = row['data'].copy()
        
        # Collect values from source columns
        values = []
        for col in source_columns:
            val = data.get(col)
            if val is not None and (not skip_empty or str(val).strip() != ''):
                values.append(str(val))
        
        # Merge
        if values:
            data[target_column] = delimiter.join(values)
            stats['rows_merged'] += 1
        else:
            data[target_column] = None
            stats['all_null_rows'] += 1
        
        transformed_rows.append({**row, 'data': data})
    
    # Schema changes
    schema_changes = {
        'added': [{
            'logical_column_key': target_column,
            'source_columns': source_columns
        }],
        'deactivated': source_columns  # Optionally deactivate sources
    }
    
    return OperationResult(
        rows=transformed_rows,
        schema_changes=schema_changes,
        stats=stats
    )
```

---

### 4. SWAP_VALUES

```python
def execute_swap_values(
    operation: Operation,
    rows: List[Dict],
    schema: Schema
) -> OperationResult:
    """
    Swap values between two columns.
    
    Typically used with scope=FILTERED to fix rows where columns are misplaced.
    
    Operation parameters:
    {
        "parameters": {
            "colA": "city",
            "colB": "state_code"
        }
    }
    """
    
    colA = operation.parameters['colA']
    colB = operation.parameters['colB']
    
    # Validate
    if not schema.has_column(colA) or not schema.has_column(colB):
        raise OperationError("Both columns must exist in schema")
    
    transformed_rows = []
    stats = {'rows_swapped': 0}
    
    for row in rows:
        data = row['data'].copy()
        
        # Swap values
        valueA = data.get(colA)
        valueB = data.get(colB)
        
        data[colA] = valueB
        data[colB] = valueA
        
        transformed_rows.append({**row, 'data': data})
        stats['rows_swapped'] += 1
    
    return OperationResult(
        rows=transformed_rows,
        schema_changes={},  # No schema change
        stats=stats
    )
```

---

### 5. SHIFT_COLUMNS

```python
def execute_shift_columns(
    operation: Operation,
    rows: List[Dict],
    schema: Schema
) -> OperationResult:
    """
    Shift column values left or right to fix delimiter break issues.
    
    Operation parameters:
    {
        "parameters": {
            "from_column": "address_line1",
            "direction": "RIGHT",  # or "LEFT"
            "steps": 1
        }
    }
    
    Example: If delimiter break caused city → state → zip to shift:
    Before: [name, city_value, state_value, zip_value, empty]
    After:  [name, empty, city_value, state_value, zip_value]
    """
    
    from_column = operation.parameters['from_column']
    direction = operation.parameters['direction']
    steps = operation.parameters.get('steps', 1)
    
    # Get ordered column list
    column_order = schema.get_ordered_column_keys()
    
    if from_column not in column_order:
        raise OperationError(f"Column {from_column} not found")
    
    start_idx = column_order.index(from_column)
    
    transformed_rows = []
    stats = {'rows_shifted': 0}
    
    for row in rows:
        data = row['data'].copy()
        
        if direction == 'RIGHT':
            # Shift values to the right
            # Move values from position start_idx onwards, steps positions right
            
            # Collect values to shift
            values_to_shift = []
            for i in range(start_idx, len(column_order)):
                col = column_order[i]
                values_to_shift.append(data.get(col))
            
            # Shift right by inserting None at the beginning
            shifted_values = [None] * steps + values_to_shift[:-steps]
            
            # Write back
            for i, val in enumerate(shifted_values):
                col = column_order[start_idx + i]
                data[col] = val
        
        elif direction == 'LEFT':
            # Shift values to the left
            values_to_shift = []
            for i in range(start_idx, len(column_order)):
                col = column_order[i]
                values_to_shift.append(data.get(col))
            
            # Shift left
            shifted_values = values_to_shift[steps:] + [None] * steps
            
            # Write back
            for i, val in enumerate(shifted_values):
                col = column_order[start_idx + i]
                data[col] = val
        
        transformed_rows.append({**row, 'data': data})
        stats['rows_shifted'] += 1
    
    return OperationResult(
        rows=transformed_rows,
        schema_changes={},
        stats=stats
    )
```

---

### 6. EXTRACT_PATTERN

```python
def execute_extract_pattern(
    operation: Operation,
    rows: List[Dict],
    schema: Schema
) -> OperationResult:
    """
    Extract pattern from source column into target column using regex.
    
    Operation parameters:
    {
        "parameters": {
            "source": "city",
            "regex": "(\\d{5}(-\\d{4})?)$",  # ZIP code at end
            "target": "postal_code",
            "remove_from_source": true  # Remove matched text from source
        }
    }
    """
    
    import re
    
    source_col = operation.parameters['source']
    regex_pattern = operation.parameters['regex']
    target_col = operation.parameters['target']
    remove_from_source = operation.parameters.get('remove_from_source', False)
    
    # Compile regex
    try:
        compiled_regex = re.compile(regex_pattern)
    except re.error as e:
        raise OperationError(f"Invalid regex pattern: {e}")
    
    transformed_rows = []
    stats = {
        'total_rows': len(rows),
        'matches_found': 0,
        'no_match': 0,
        'null_values': 0
    }
    
    for row in rows:
        data = row['data'].copy()
        source_value = data.get(source_col)
        
        if source_value is None or source_value == '':
            stats['null_values'] += 1
            data[target_col] = None
            transformed_rows.append({**row, 'data': data})
            continue
        
        # Search for pattern
        match = compiled_regex.search(str(source_value))
        
        if match:
            # Extract matched text
            extracted = match.group(1) if match.groups() else match.group(0)
            data[target_col] = extracted
            stats['matches_found'] += 1
            
            # Optionally remove from source
            if remove_from_source:
                data[source_col] = str(source_value).replace(match.group(0), '').strip()
        else:
            data[target_col] = None
            stats['no_match'] += 1
        
        transformed_rows.append({**row, 'data': data})
    
    # Schema changes
    schema_changes = {
        'added': [{
            'logical_column_key': target_col,
            'extracted_from': source_col
        }]
    }
    
    return OperationResult(
        rows=transformed_rows,
        schema_changes=schema_changes,
        stats=stats
    )
```

---

## Profiling & Readiness Checks

### Compute Version Profile

```python
def compute_version_profile(version_id: UUID, schema: Schema) -> Dict:
    """
    Compute profiling statistics for all columns in version.
    
    Returns:
    {
        "total_rows": 15423,
        "columns": {
            "customer_name": {
                "null_count": 0,
                "null_percent": 0.0,
                "unique_count": 15234,
                "max_length": 120,
                "min_length": 3,
                "avg_length": 28.5,
                "patterns": [
                    {"pattern": "^[A-Z][a-z]+ [A-Z][a-z]+$", "count": 12000},
                    {"pattern": "^.* Corp$", "count": 2000}
                ]
            },
            ...
        }
    }
    """
    
    total_rows = get_row_count(version_id)
    column_profiles = {}
    
    for column in schema.get_active_columns():
        column_key = column.logical_column_key
        
        # Collect all values for this column
        all_values = fetch_column_values(version_id, column_key)
        
        # Compute statistics
        null_count = sum(1 for v in all_values if v is None or v == '')
        non_null_values = [v for v in all_values if v is not None and v != '']
        
        profile = {
            'null_count': null_count,
            'null_percent': round((null_count / total_rows) * 100, 2),
            'unique_count': len(set(non_null_values)),
        }
        
        # String statistics
        if non_null_values:
            str_values = [str(v) for v in non_null_values]
            profile['max_length'] = max(len(v) for v in str_values)
            profile['min_length'] = min(len(v) for v in str_values)
            profile['avg_length'] = round(sum(len(v) for v in str_values) / len(str_values), 1)
            
            # Detect common patterns (sample-based for performance)
            sample_size = min(1000, len(str_values))
            sample_values = random.sample(str_values, sample_size)
            profile['patterns'] = detect_common_patterns(sample_values)
        
        column_profiles[column_key] = profile
    
    return {
        'total_rows': total_rows,
        'columns': column_profiles
    }
```

### Run Readiness Checks

```python
def run_readiness_checks(
    version_id: UUID,
    schema: Schema,
    profile: Dict
) -> List[ReadinessCheck]:
    """
    Run all configured readiness checks against version.
    
    Standard checks:
    1. REQUIRED_TAGS_PRESENT
    2. NO_EMPTY_HEADER_COLUMNS
    3. NO_MIXED_PURPOSE_COLUMNS
    4. NULL_THRESHOLD_NOT_EXCEEDED
    5. SPLIT_SUCCESS_RATE_ABOVE_THRESHOLD
    """
    
    results = []
    
    # Check 1: Required tags present
    required_tags = get_required_tags_for_dataset(version_id)
    tagged_columns = schema.get_tagged_columns()
    
    missing_tags = set(required_tags) - set(tagged_columns.keys())
    
    if missing_tags:
        results.append(ReadinessCheck(
            check_code='REQUIRED_TAGS_PRESENT',
            status='FAIL',
            message=f"Missing required tags: {', '.join(missing_tags)}",
            details={'missing_tags': list(missing_tags)}
        ))
    else:
        results.append(ReadinessCheck(
            check_code='REQUIRED_TAGS_PRESENT',
            status='PASS',
            message='All required tags are present'
        ))
    
    # Check 2: No empty header columns
    empty_columns = [
        col.logical_column_key
        for col in schema.get_active_columns()
        if not col.display_name or col.display_name.strip() == ''
    ]
    
    if empty_columns:
        results.append(ReadinessCheck(
            check_code='NO_EMPTY_HEADER_COLUMNS',
            status='FAIL',
            message=f"Found {len(empty_columns)} columns with empty headers",
            details={'columns': empty_columns}
        ))
    else:
        results.append(ReadinessCheck(
            check_code='NO_EMPTY_HEADER_COLUMNS',
            status='PASS',
            message='All columns have valid headers'
        ))
    
    # Check 3: Null threshold
    null_threshold = 50  # Configurable per project
    high_null_columns = []
    
    for col_key, col_profile in profile['columns'].items():
        if col_profile['null_percent'] > null_threshold:
            high_null_columns.append({
                'column': col_key,
                'null_percent': col_profile['null_percent']
            })
    
    if high_null_columns:
        results.append(ReadinessCheck(
            check_code='NULL_THRESHOLD_NOT_EXCEEDED',
            status='WARN',
            message=f"{len(high_null_columns)} columns exceed {null_threshold}% null threshold",
            details={'columns': high_null_columns}
        ))
    else:
        results.append(ReadinessCheck(
            check_code='NULL_THRESHOLD_NOT_EXCEEDED',
            status='PASS',
            message='All columns within acceptable null thresholds'
        ))
    
    # Additional checks...
    
    return results
```

---

## Error Handling

### Error Types

```python
class MaterializationError(Exception):
    """Base error for materialization failures."""
    pass

class OperationError(MaterializationError):
    """Error during operation execution."""
    pass

class ValidationError(MaterializationError):
    """Validation failure."""
    pass

class SplitError(OperationError):
    """Split operation specific error."""
    pass

class SchemaError(MaterializationError):
    """Schema-related error."""
    pass
```

### Error Recovery

```python
def handle_materialization_error(
    version_id: UUID,
    error: Exception,
    context: Dict
):
    """
    Handle errors during materialization with appropriate recovery.
    
    Recovery strategies:
    1. Transient errors (DB connection) → Retry with exponential backoff
    2. Validation errors → Mark version FAILED, preserve partial state
    3. Data errors → Log details, allow inspection
    """
    
    if isinstance(error, TransientError):
        # Retry logic
        retry_count = context.get('retry_count', 0)
        if retry_count < MAX_RETRIES:
            delay = 2 ** retry_count  # Exponential backoff
            time.sleep(delay)
            return 'RETRY'
    
    # Mark version as failed
    update_version_status(
        version_id=version_id,
        status='FAILED',
        error_details={
            'error_type': type(error).__name__,
            'message': str(error),
            'context': context,
            'timestamp': datetime.now().isoformat()
        }
    )
    
    # Create issue in Workbench
    create_issue(
        version_id=version_id,
        issue_type='MATERIALIZATION_FAILURE',
        description=str(error),
        severity='HIGH'
    )
    
    return 'FAILED'
```

---

## Performance Optimization

### 1. Chunking Strategy

```python
def get_optimal_chunk_size(
    total_rows: int,
    operation_count: int,
    available_memory_mb: int = 1024
) -> int:
    """
    Calculate optimal chunk size based on dataset and operations.
    
    Heuristics:
    - Larger chunks for simple operations (rename, reorder)
    - Smaller chunks for complex operations (split with regex)
    - Memory-aware chunking
    """
    
    # Base chunk size
    base_chunk = 10000
    
    # Adjust for operation complexity
    if operation_count > 10:
        base_chunk = 5000
    elif operation_count < 3:
        base_chunk = 20000
    
    # Adjust for dataset size
    if total_rows < 10000:
        return total_rows  # Process in one chunk
    elif total_rows > 10000000:
        base_chunk = 5000  # Smaller chunks for very large datasets
    
    # Memory constraint (rough estimate: 1 row ≈ 1KB)
    max_chunk_by_memory = (available_memory_mb * 1024) / 2  # Conservative
    
    return min(base_chunk, int(max_chunk_by_memory))
```

### 2. Parallel Processing (Future Enhancement)

```python
def materialize_with_parallel_processing(
    transform_set_id: UUID,
    worker_count: int = 4
) -> UUID:
    """
    Process chunks in parallel using multiple workers.
    
    Note: Requires careful coordination of schema evolution
    and sequential operation dependencies.
    """
    
    # Load context
    transform_set = load_transform_set(transform_set_id)
    operations = load_operations(transform_set_id)
    
    # Identify parallelizable operations
    # (Operations without dependencies on previous operations)
    parallel_ops = identify_parallelizable_operations(operations)
    sequential_ops = [op for op in operations if op not in parallel_ops]
    
    # Create execution plan
    # Phase 1: Execute sequential ops
    # Phase 2: Execute parallel ops across chunks
    # Phase 3: Merge and finalize
    
    # Implementation details...
    pass
```

---

## Testing Recommendations

### Unit Tests

```python
# Test individual operations
def test_split_column_with_delimiter():
    rows = [
        {'row_number': 1, 'data': {'full_name': 'John Doe'}},
        {'row_number': 2, 'data': {'full_name': 'Jane Smith'}},
    ]
    
    operation = Operation(
        op_type='SPLIT_COLUMN',
        input_columns=['full_name'],
        output_columns=['first_name', 'last_name'],
        parameters={'strategy': 'delimiter', 'delimiter': ' ', 'strict': False}
    )
    
    result = execute_split_column(operation, rows, schema)
    
    assert result.rows[0]['data']['first_name'] == 'John'
    assert result.rows[0]['data']['last_name'] == 'Doe'
    assert result.stats['successful_splits'] == 2

# Test error handling
def test_split_column_strict_mode_failure():
    rows = [{'row_number': 1, 'data': {'full_name': 'Madonna'}}]  # Only one part
    
    operation = Operation(
        op_type='SPLIT_COLUMN',
        input_columns=['full_name'],
        output_columns=['first_name', 'last_name'],
        parameters={'strategy': 'delimiter', 'delimiter': ' ', 'strict': True}
    )
    
    with pytest.raises(OperationError):
        execute_split_column(operation, rows, schema)
```

---

## Conclusion

This document provides the algorithmic foundation for implementing the DASM materialization worker. Key design principles:

1. **Immutability**: Never modify parent versions
2. **Determinism**: Same operations always produce same results
3. **Audit**: Every transformation is traceable
4. **Resilience**: Graceful error handling and recovery
5. **Performance**: Chunked processing for scalability

Development teams should:
- Implement operations one at a time with comprehensive tests
- Use transaction boundaries carefully
- Monitor memory usage during chunk processing
- Create detailed logging for debugging
- Build admin tools for inspecting failed jobs

---

*Document Version: 1.0*  
*Author: DataForge AI Architecture Team*  
*Date: December 25, 2025*
