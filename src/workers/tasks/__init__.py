"""
Tasks Package Initialization

Create this file at: src/workers/tasks/__init__.py

This initializes the tasks package for Celery workers.
"""

# Import existing task modules
from .data_cleaning import *
from .oracle_fusion import *


from .oracle_fusion.test_tasks import (
    test_celery,
    test_database,
    test_models,
)

# Import transformation and address enrichment tasks
from .transformation import (
	apply_rules_engine_task
)
	
from .address_enrichment import (
	osm_validate_task
)

# Import data cleaning tasks
from .data_cleaning import (
    clean_dataset_task,
    batch_clean_files_task,
    cleanup_old_cleaned_files_task
)

# from .oracle_fusion.schema_tasks import (
#     extract_schema_from_endpoint,
#     generate_endpoint_template,
# )
# from .oracle_fusion.validation_tasks import (
#     validate_endpoint_configuration,
#     test_endpoint_connectivity,
# )

# Phase 3 imports (will be added later)
# from .oracle_fusion.load_tasks import (
#     load_single_record,
#     load_batch_records,
#     execute_full_load,
# )

__all__ = [
    # Test Tasks
    "test_celery",
    "test_database",
    "test_models",
    
    # Transformation tasks
    'apply_rules_engine_task',
    
    # Address enrichment tasks
    'osm_validate_task',
        
    # Data Cleaning
    "clean_dataset_task",
    "batch_clean_files_task",
    "cleanup_old_cleaned_files_task",
    
    # Phase 2 - Schema & Validation Tasks (coming soon)
    # "extract_schema_from_endpoint",
    # "generate_endpoint_template",
    # "validate_endpoint_configuration",
    # "test_endpoint_connectivity",
    
    # Phase 3 - Load Tasks (coming soon)
    # "load_single_record",
    # "load_batch_records",
    # "execute_full_load",
]
