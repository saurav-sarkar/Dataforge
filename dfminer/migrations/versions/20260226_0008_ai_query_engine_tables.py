"""AI Query Engine tables — query history, feedback, training corpus, embeddings.

Week 17: DFMiner AI Query Engine Enhancement — Schema Embeddings + Enhanced Context.
- dfminer_ai_queries: NL→SQL generation history with context tracking
- dfminer_ai_feedback: User ratings/corrections for learning loop
- dfminer_ai_training_corpus: Approved schema docs for RAG retrieval
- dfminer_ai_embeddings: PGVector embeddings for semantic search

Revision ID: 20260226_0008_ai_query_engine_tables
Revises: 20260226_0007_admin_table_access_data_masking
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "20260226_0008_ai_query_engine_tables"
down_revision = "20260226_0007_admin_table_access_data_masking"
branch_labels = None
depends_on = None


def _pgvector_available() -> bool:
    """Check if pgvector extension is available on this PostgreSQL installation."""
    conn = op.get_bind()
    result = conn.execute(
        sa.text("SELECT 1 FROM pg_available_extensions WHERE name = 'vector'")
    )
    return result.fetchone() is not None


def upgrade() -> None:
    has_pgvector = _pgvector_available()

    if has_pgvector:
        op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    # ── AI Queries (NL→SQL history) ──────────────────────────────────────
    op.create_table(
        "dfminer_ai_queries",
        sa.Column("id", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column("user_id", sa.String(255), nullable=False, index=True),
        sa.Column("connection_id", postgresql.UUID(as_uuid=False), nullable=True, index=True),
        sa.Column("question", sa.Text(), nullable=False),
        sa.Column("generated_sql", sa.Text(), nullable=True),
        sa.Column("executed_sql", sa.Text(), nullable=True),
        sa.Column("explanation", sa.Text(), nullable=True),
        sa.Column("tables_used", postgresql.JSONB(), nullable=True),
        sa.Column("confidence", sa.String(20), nullable=False, server_default="medium"),
        sa.Column("correctness_score", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(50), nullable=False, server_default="generated", index=True),
        sa.Column("rows_returned", sa.Integer(), nullable=True),
        sa.Column("execution_time_ms", sa.Integer(), nullable=True),
        sa.Column("context_docs", postgresql.JSONB(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
            index=True,
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    # ── AI Feedback (user ratings) ───────────────────────────────────────
    op.create_table(
        "dfminer_ai_feedback",
        sa.Column("id", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column(
            "ai_query_id",
            postgresql.UUID(as_uuid=False),
            sa.ForeignKey("dfminer_ai_queries.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("user_id", sa.String(255), nullable=False, index=True),
        sa.Column("rating", sa.Integer(), nullable=False),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column("corrected_sql", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    # ── AI Training Corpus (RAG documents) ───────────────────────────────
    op.create_table(
        "dfminer_ai_training_corpus",
        sa.Column("id", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column("doc_type", sa.String(50), nullable=False, index=True),
        sa.Column("doc_id", sa.String(255), nullable=False, index=True),
        sa.Column("title", sa.String(500), nullable=True),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("metadata", postgresql.JSONB(), nullable=True),
        sa.Column("source", sa.String(100), nullable=False, server_default="manual"),
        sa.Column("is_approved", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("approved_by", sa.String(255), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by", sa.String(255), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    # Unique constraint: one doc per type+id
    op.create_index(
        "ix_training_corpus_doc_type_id",
        "dfminer_ai_training_corpus",
        ["doc_type", "doc_id"],
        unique=True,
    )

    # ── AI Embeddings ────────────────────────────────────────────────────
    # Column starts as TEXT; upgraded to vector(1536) if pgvector is available.
    op.create_table(
        "dfminer_ai_embeddings",
        sa.Column("id", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column("doc_type", sa.String(50), nullable=False, index=True),
        sa.Column("doc_id", sa.String(255), nullable=False, index=True),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("embedding", sa.Text(), nullable=True),
        sa.Column("metadata", postgresql.JSONB(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    # Unique constraint: one embedding per type+id
    op.create_index(
        "ix_embeddings_doc_type_id",
        "dfminer_ai_embeddings",
        ["doc_type", "doc_id"],
        unique=True,
    )

    if has_pgvector:
        # Convert embedding column to vector type
        op.execute(
            "ALTER TABLE dfminer_ai_embeddings "
            "ALTER COLUMN embedding TYPE vector(1536) USING embedding::vector(1536)"
        )
        # IVFFlat index for approximate nearest neighbor search
        op.execute(
            "CREATE INDEX ix_embeddings_vector_cosine "
            "ON dfminer_ai_embeddings USING ivfflat (embedding vector_cosine_ops) "
            "WITH (lists = 100)"
        )


def downgrade() -> None:
    # Drop vector index if it exists (may not exist if pgvector wasn't available)
    conn = op.get_bind()
    result = conn.execute(
        sa.text(
            "SELECT 1 FROM pg_indexes WHERE indexname = 'ix_embeddings_vector_cosine'"
        )
    )
    if result.fetchone():
        op.drop_index("ix_embeddings_vector_cosine", table_name="dfminer_ai_embeddings")

    op.drop_index("ix_embeddings_doc_type_id", table_name="dfminer_ai_embeddings")
    op.drop_table("dfminer_ai_embeddings")

    op.drop_index("ix_training_corpus_doc_type_id", table_name="dfminer_ai_training_corpus")
    op.drop_table("dfminer_ai_training_corpus")

    op.drop_table("dfminer_ai_feedback")
    op.drop_table("dfminer_ai_queries")
