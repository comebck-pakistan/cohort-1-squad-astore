import unittest
from pathlib import Path


MIGRATION = (
    Path(__file__).resolve().parents[2]
    / "supabase"
    / "migrations"
    / "20260823020000_add_knowledge_retrieval.sql"
)


class KnowledgeMigrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sql = MIGRATION.read_text(encoding="utf-8").lower()

    def test_vector_schema_and_lifecycle_constraints(self):
        for fragment in (
            "create extension if not exists vector",
            "create table public.knowledge_documents",
            "create table public.knowledge_chunks",
            "extensions.vector(1536) not null",
            "status in ('processing', 'active', 'failed', 'retired')",
            "source_type in ('textbook', 'syllabus', 'reference', 'other')",
            "unique (document_id, chunk_index)",
            "on delete cascade",
            "using hnsw (embedding extensions.vector_cosine_ops)",
        ):
            self.assertIn(fragment, self.sql)

    def test_browser_roles_have_no_access(self):
        self.assertIn(
            "revoke all on public.knowledge_documents from anon, authenticated",
            self.sql,
        )
        self.assertIn(
            "revoke all on public.knowledge_chunks from anon, authenticated",
            self.sql,
        )
        self.assertIn("enable row level security", self.sql)
        self.assertNotIn("create policy", self.sql)
        self.assertIn(
            "grant all on public.knowledge_documents, public.knowledge_chunks to service_role",
            self.sql,
        )


if __name__ == "__main__":
    unittest.main()
