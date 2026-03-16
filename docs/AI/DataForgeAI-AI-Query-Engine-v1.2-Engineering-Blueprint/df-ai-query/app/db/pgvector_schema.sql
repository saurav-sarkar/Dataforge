-- Enable pgvector
CREATE EXTENSION IF NOT EXISTS vector;

-- A simple doc store for schema/glossary/templates embeddings.
-- In production you may want partitioning + more metadata columns.
CREATE TABLE IF NOT EXISTS df_ai_embeddings (
  id BIGSERIAL PRIMARY KEY,
  doc_type TEXT NOT NULL,              -- table_doc | column_doc | relationship_doc | template_doc | glossary_doc
  doc_id TEXT NOT NULL,                -- external id (e.g. table:HZ_PARTIES or template:TRN_MISSING)
  text TEXT NOT NULL,
  embedding vector(1536),              -- adjust dimensions to your embedding model
  metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_df_ai_embeddings_doc_type ON df_ai_embeddings (doc_type);
CREATE INDEX IF NOT EXISTS idx_df_ai_embeddings_doc_id ON df_ai_embeddings (doc_id);

-- Vector index (IVFFlat). Requires ANALYZE after populating.
-- Tune lists parameter for your data volume.
CREATE INDEX IF NOT EXISTS idx_df_ai_embeddings_vec
  ON df_ai_embeddings
  USING ivfflat (embedding vector_cosine_ops)
  WITH (lists = 100);

-- AI query history (minimal)
CREATE TABLE IF NOT EXISTS df_ai_queries (
  id BIGSERIAL PRIMARY KEY,
  user_id TEXT,
  question TEXT NOT NULL,
  generated_sql TEXT NOT NULL,
  executed_sql TEXT,
  status TEXT NOT NULL DEFAULT 'generated',
  rows_returned INT,
  execution_time_ms INT,
  context JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Feedback table (minimal)
CREATE TABLE IF NOT EXISTS df_ai_feedback (
  id BIGSERIAL PRIMARY KEY,
  ai_query_id BIGINT REFERENCES df_ai_queries(id) ON DELETE CASCADE,
  user_id TEXT,
  rating INT,                 -- -1, 0, +1
  comment TEXT,
  corrected_sql TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
