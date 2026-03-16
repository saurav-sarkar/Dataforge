"""
Oracle Fusion Loader Tasks Package

Complete task modules for the Oracle Fusion Loader:
- test_tasks: Verification and health checks
- schema_tasks: Schema extraction and template generation
- validation_tasks: Endpoint and mapping validation
- load_execution_task: Per-row POST execution + response capture
- orchestration_task: Multi-entity sequenced loading
"""

# Test Tasks
from .test_tasks import (
    test_celery,
    test_database,
    test_models,
)

# Schema Tasks
from .schema_tasks import (
    extract_rest_schema,
    extract_soap_schema,
    generate_endpoint_template,
)

# Validation Tasks
from .validation_tasks import (
    validate_endpoint_configuration,
    test_endpoint_connectivity,
    validate_payload,
)

# Load Execution Task (Phase 5B — replaces legacy load_tasks)
from .load_execution_task import execute_oracle_load_task

# Load Orchestration Task (Phase 6)
from .orchestration_task import orchestrate_entity_load_task

__all__ = [
    # Test tasks
    'test_celery',
    'test_database',
    'test_models',

    # Schema tasks
    'extract_rest_schema',
    'extract_soap_schema',
    'generate_endpoint_template',

    # Validation tasks
    'validate_endpoint_configuration',
    'test_endpoint_connectivity',
    'validate_payload',

    # Load tasks (Phase 5B + 6)
    'execute_oracle_load_task',
    'orchestrate_entity_load_task',
]

