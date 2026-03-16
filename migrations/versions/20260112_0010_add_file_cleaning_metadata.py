"""Add file cleaning metadata columns

Revision ID: 20260112_0010_add_file_cleaning_metadata
Revises: 20260107_0009_create_files_catalog
Create Date: 2026-01-12 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '20260112_0010_add_file_cleaning_metadata'
down_revision = '20260107_0009_create_files_catalog'
branch_labels = None
depends_on = None


def upgrade():
    """
    Add columns to file_catalog table for tracking data cleaning operations
    
    New columns (9 total):
    - cleaning_execution_id: Link to rule_executions table
    - quality_score: Overall data quality score (0-100)
    - cleaning_status: Status of cleaning operation
    - cleaning_started_at: When cleaning process started
    - cleaning_completed_at: When cleaning process completed
    - cleaning_duration_seconds: Duration of cleaning process
    - cleaning_records_processed: Number of records processed
    - cleaning_records_modified: Number of records modified
    - cleaning_error_message: Error message if cleaning failed
    """
    
    # Check which columns already exist (for idempotency)
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    existing_columns = {col['name'] for col in inspector.get_columns('file_catalog')}
    
    # 1. Add cleaning_execution_id column (if not exists)
    if 'cleaning_execution_id' not in existing_columns:
        op.add_column(
            'file_catalog',
            sa.Column(
                'cleaning_execution_id',
                postgresql.UUID(as_uuid=True),
                nullable=True,
                comment='Foreign key to rule_executions table'
            )
        )
        print("✓ Added column: cleaning_execution_id")
        
        # Add foreign key constraint
        try:
            op.create_foreign_key(
                'fk_file_catalog_cleaning_execution',
                'file_catalog',
                'rule_executions',
                ['cleaning_execution_id'],
                ['id'],
                ondelete='SET NULL'
            )
            print("✓ Added foreign key: fk_file_catalog_cleaning_execution")
        except Exception as e:
            print(f"⚠ Foreign key may already exist: {e}")
    else:
        print("⚠ Column already exists: cleaning_execution_id")
    
    # 2. Add quality_score column (if not exists)
    if 'quality_score' not in existing_columns:
        op.add_column(
            'file_catalog',
            sa.Column(
                'quality_score',
                sa.DECIMAL(precision=5, scale=2),
                nullable=True,
                comment='Overall data quality score (0-100)'
            )
        )
        print("✓ Added column: quality_score")
    else:
        print("⚠ Column already exists: quality_score")
    
    # 3. Add cleaning_status column (if not exists)
    if 'cleaning_status' not in existing_columns:
        op.add_column(
            'file_catalog',
            sa.Column(
                'cleaning_status',
                sa.VARCHAR(length=50),
                nullable=True,
                comment='Status: PENDING, RUNNING, COMPLETED, FAILED'
            )
        )
        print("✓ Added column: cleaning_status")
    else:
        print("⚠ Column already exists: cleaning_status")
    
    # 4. Add cleaning_started_at column (if not exists) - THIS WAS MISSING!
    if 'cleaning_started_at' not in existing_columns:
        op.add_column(
            'file_catalog',
            sa.Column(
                'cleaning_started_at',
                sa.TIMESTAMP(timezone=True),
                nullable=True,
                comment='Timestamp when cleaning started'
            )
        )
        print("✓ Added column: cleaning_started_at")
    else:
        print("⚠ Column already exists: cleaning_started_at")
    
    # 5. Add cleaning_completed_at column (if not exists) - OLD NAME WAS WRONG!
    if 'cleaning_completed_at' not in existing_columns:
        op.add_column(
            'file_catalog',
            sa.Column(
                'cleaning_completed_at',
                sa.TIMESTAMP(timezone=True),
                nullable=True,
                comment='Timestamp when cleaning completed'
            )
        )
        print("✓ Added column: cleaning_completed_at")
    else:
        print("⚠ Column already exists: cleaning_completed_at")
    
    # 6. Add cleaning_duration_seconds column (if not exists) - THIS WAS MISSING!
    if 'cleaning_duration_seconds' not in existing_columns:
        op.add_column(
            'file_catalog',
            sa.Column(
                'cleaning_duration_seconds',
                sa.DECIMAL(precision=10, scale=2),
                nullable=True,
                comment='Duration of cleaning process in seconds'
            )
        )
        print("✓ Added column: cleaning_duration_seconds")
    else:
        print("⚠ Column already exists: cleaning_duration_seconds")
    
    # 7. Add cleaning_records_processed column (if not exists) - THIS WAS MISSING!
    if 'cleaning_records_processed' not in existing_columns:
        op.add_column(
            'file_catalog',
            sa.Column(
                'cleaning_records_processed',
                sa.INTEGER,
                nullable=True,
                comment='Number of records processed during cleaning'
            )
        )
        print("✓ Added column: cleaning_records_processed")
    else:
        print("⚠ Column already exists: cleaning_records_processed")
    
    # 8. Add cleaning_records_modified column (if not exists) - THIS WAS MISSING!
    if 'cleaning_records_modified' not in existing_columns:
        op.add_column(
            'file_catalog',
            sa.Column(
                'cleaning_records_modified',
                sa.INTEGER,
                nullable=True,
                comment='Number of records modified during cleaning'
            )
        )
        print("✓ Added column: cleaning_records_modified")
    else:
        print("⚠ Column already exists: cleaning_records_modified")
    
    # 9. Add cleaning_error_message column (if not exists) - OLD NAME WAS WRONG!
    if 'cleaning_error_message' not in existing_columns:
        op.add_column(
            'file_catalog',
            sa.Column(
                'cleaning_error_message',
                sa.TEXT,
                nullable=True,
                comment='Error message if cleaning failed'
            )
        )
        print("✓ Added column: cleaning_error_message")
    else:
        print("⚠ Column already exists: cleaning_error_message")
    
    # Create indexes (with existence checks)
    existing_indexes = {idx['name'] for idx in inspector.get_indexes('file_catalog')}
    
    if 'ix_file_catalog_cleaning_status' not in existing_indexes:
        op.create_index(
            'ix_file_catalog_cleaning_status',
            'file_catalog',
            ['cleaning_status'],
            unique=False
        )
        print("✓ Created index: ix_file_catalog_cleaning_status")
    
    if 'ix_file_catalog_quality_score' not in existing_indexes:
        op.create_index(
            'ix_file_catalog_quality_score',
            'file_catalog',
            ['quality_score'],
            unique=False
        )
        print("✓ Created index: ix_file_catalog_quality_score")
    
    if 'ix_file_catalog_cleaning_started_at' not in existing_indexes:
        op.create_index(
            'ix_file_catalog_cleaning_started_at',
            'file_catalog',
            ['cleaning_started_at'],
            unique=False
        )
        print("✓ Created index: ix_file_catalog_cleaning_started_at")
    
    if 'ix_file_catalog_cleaning_completed_at' not in existing_indexes:
        op.create_index(
            'ix_file_catalog_cleaning_completed_at',
            'file_catalog',
            ['cleaning_completed_at'],
            unique=False
        )
        print("✓ Created index: ix_file_catalog_cleaning_completed_at")
    
    print("✓ Added file cleaning metadata columns to file_catalog")


def downgrade():
    """
    Remove file cleaning metadata columns
    """
    # Drop indexes (with error handling)
    indexes_to_drop = [
        'ix_file_catalog_cleaning_completed_at',
        'ix_file_catalog_cleaning_started_at',
        'ix_file_catalog_quality_score',
        'ix_file_catalog_cleaning_status'
    ]
    
    for index_name in indexes_to_drop:
        try:
            op.drop_index(index_name, table_name='file_catalog')
            print(f"✓ Dropped index: {index_name}")
        except Exception as e:
            print(f"⚠ Could not drop index {index_name}: {e}")
    
    # Drop columns (in reverse order of creation)
    columns_to_drop = [
        'cleaning_error_message',
        'cleaning_records_modified',
        'cleaning_records_processed',
        'cleaning_duration_seconds',
        'cleaning_completed_at',
        'cleaning_started_at',
        'cleaning_status',
        'quality_score'
    ]
    
    for column_name in columns_to_drop:
        try:
            op.drop_column('file_catalog', column_name)
            print(f"✓ Dropped column: {column_name}")
        except Exception as e:
            print(f"⚠ Could not drop column {column_name}: {e}")
    
    # Drop foreign key and column
    try:
        op.drop_constraint('fk_file_catalog_cleaning_execution', 'file_catalog', type_='foreignkey')
        print("✓ Dropped foreign key: fk_file_catalog_cleaning_execution")
    except Exception as e:
        print(f"⚠ Could not drop foreign key: {e}")
    
    try:
        op.drop_column('file_catalog', 'cleaning_execution_id')
        print("✓ Dropped column: cleaning_execution_id")
    except Exception as e:
        print(f"⚠ Could not drop column cleaning_execution_id: {e}")
    
    print("✓ Removed file cleaning metadata columns from file_catalog")
