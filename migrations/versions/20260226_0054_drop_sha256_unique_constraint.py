"""Drop unique constraints on file_catalog.sha256_hash and
file_catalog.minio_object_key — allow same file to be uploaded multiple
times (different waves, batches, or updated versions).

Also drops the legacy ix_files_sha256_hash if it still exists.

Revision ID: 20260226_0054_drop_sha256_unique_constraint
Revises: 20260225_0053_schema_field_classification
"""

revision = '20260226_0054_drop_sha256_unique_constraint'
down_revision = '20260225_0053_schema_field_classification'
branch_labels = None
depends_on = None

from alembic import op


def upgrade() -> None:
    # Drop unique constraint on file_catalog.sha256_hash
    op.drop_constraint('file_catalog_sha256_hash_key', 'file_catalog', type_='unique')
    # Add a non-unique index for lookups
    op.create_index('idx_file_catalog_sha256', 'file_catalog', ['sha256_hash'])

    # Drop unique constraint on file_catalog.minio_object_key
    # (same file re-uploaded gets a new MinIO key, but it shouldn't block)
    op.drop_constraint('file_catalog_minio_object_key_key', 'file_catalog', type_='unique')

    # Drop legacy unique index on files table if it still exists
    try:
        op.drop_index('ix_files_sha256_hash', table_name='files')
    except Exception:
        pass  # Already dropped or table doesn't exist


def downgrade() -> None:
    op.drop_index('idx_file_catalog_sha256', table_name='file_catalog')
    op.create_unique_constraint('file_catalog_sha256_hash_key', 'file_catalog', ['sha256_hash'])
    op.create_unique_constraint('file_catalog_minio_object_key_key', 'file_catalog', ['minio_object_key'])
    op.create_index('ix_files_sha256_hash', 'files', ['sha256_hash'], unique=True)
