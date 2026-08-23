-- Backend-owned educational retrieval corpus. No browser role receives access.

CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA extensions;

CREATE TABLE public.knowledge_documents (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  title text NOT NULL,
  source_type text NOT NULL,
  subject text,
  publisher text,
  edition text,
  source_reference text NOT NULL,
  content_hash text NOT NULL UNIQUE,
  status text NOT NULL DEFAULT 'processing',
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT knowledge_documents_title_valid
    CHECK (char_length(trim(title)) BETWEEN 1 AND 300),
  CONSTRAINT knowledge_documents_source_type_valid
    CHECK (source_type IN ('textbook', 'syllabus', 'reference', 'other')),
  CONSTRAINT knowledge_documents_source_reference_valid
    CHECK (char_length(trim(source_reference)) BETWEEN 1 AND 500),
  CONSTRAINT knowledge_documents_hash_valid
    CHECK (content_hash ~ '^[0-9a-f]{64}$'),
  CONSTRAINT knowledge_documents_status_valid
    CHECK (status IN ('processing', 'active', 'failed', 'retired'))
);

CREATE INDEX knowledge_documents_status_subject_idx
  ON public.knowledge_documents (status, subject);

CREATE FUNCTION public.set_knowledge_documents_updated_at()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = ''
AS $$
BEGIN
  NEW.updated_at = now();
  RETURN NEW;
END;
$$;

CREATE TRIGGER set_knowledge_documents_updated_at
  BEFORE UPDATE ON public.knowledge_documents
  FOR EACH ROW
  EXECUTE FUNCTION public.set_knowledge_documents_updated_at();

CREATE TABLE public.knowledge_chunks (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  document_id uuid NOT NULL
    REFERENCES public.knowledge_documents(id) ON DELETE CASCADE,
  chunk_index integer NOT NULL,
  content text NOT NULL,
  subject text,
  topic text,
  chapter text,
  section text,
  page_start integer,
  page_end integer,
  embedding extensions.vector(1536) NOT NULL,
  embedding_model text NOT NULL,
  content_hash text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT knowledge_chunks_document_index_unique
    UNIQUE (document_id, chunk_index),
  CONSTRAINT knowledge_chunks_index_nonnegative CHECK (chunk_index >= 0),
  CONSTRAINT knowledge_chunks_content_valid
    CHECK (char_length(trim(content)) BETWEEN 1 AND 12000),
  CONSTRAINT knowledge_chunks_page_start_valid
    CHECK (page_start IS NULL OR page_start > 0),
  CONSTRAINT knowledge_chunks_page_end_valid
    CHECK (page_end IS NULL OR page_end > 0),
  CONSTRAINT knowledge_chunks_page_range_valid
    CHECK (page_start IS NULL OR page_end IS NULL OR page_end >= page_start),
  CONSTRAINT knowledge_chunks_embedding_model_valid
    CHECK (char_length(trim(embedding_model)) BETWEEN 1 AND 200),
  CONSTRAINT knowledge_chunks_hash_valid
    CHECK (content_hash ~ '^[0-9a-f]{64}$')
);

CREATE INDEX knowledge_chunks_document_order_idx
  ON public.knowledge_chunks (document_id, chunk_index);

CREATE INDEX knowledge_chunks_subject_topic_idx
  ON public.knowledge_chunks (subject, topic);

CREATE INDEX knowledge_chunks_embedding_model_idx
  ON public.knowledge_chunks (embedding_model);

-- Retrieval remains correct with an exact scan if the planner does not use this index.
CREATE INDEX knowledge_chunks_embedding_hnsw_idx
  ON public.knowledge_chunks
  USING hnsw (embedding extensions.vector_cosine_ops)
  WITH (m = 16, ef_construction = 64);

ALTER TABLE public.knowledge_documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.knowledge_chunks ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON public.knowledge_documents FROM anon, authenticated;
REVOKE ALL ON public.knowledge_chunks FROM anon, authenticated;

GRANT ALL ON public.knowledge_documents, public.knowledge_chunks TO service_role;
