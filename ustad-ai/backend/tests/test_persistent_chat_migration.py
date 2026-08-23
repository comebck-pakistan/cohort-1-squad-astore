from pathlib import Path
import unittest


MIGRATION = (
    Path(__file__).parents[2]
    / "supabase"
    / "migrations"
    / "20260823010000_add_persistent_chats.sql"
)


class PersistentChatMigrationContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sql = MIGRATION.read_text(encoding="utf-8")

    def test_migration_creates_only_final_phase_two_tables(self):
        self.assertIn("CREATE TABLE public.chats", self.sql)
        self.assertIn("CREATE TABLE public.chat_messages", self.sql)
        self.assertNotIn("legacy_chat", self.sql)
        self.assertNotIn("ALTER TABLE public.chat_messages RENAME", self.sql)
        self.assertNotIn("DROP TABLE", self.sql.upper())
        self.assertNotIn("CREATE TABLE IF NOT EXISTS", self.sql.upper())

    def test_migration_has_no_backfill_or_archive_behavior(self):
        self.assertNotIn("INSERT INTO public.chats", self.sql)
        self.assertNotIn("INSERT INTO public.chat_messages", self.sql)
        self.assertNotIn("imported_from", self.sql)
        self.assertNotIn("system", self.sql.lower())

    def test_new_schema_has_owner_idempotency_rls_and_cascade_contracts(self):
        for fragment in (
            "UNIQUE (id, user_id)",
            "UNIQUE (user_id, request_id, role)",
            "FOREIGN KEY (chat_id, user_id)",
            "ON DELETE CASCADE",
            "ALTER TABLE public.chats ENABLE ROW LEVEL SECURITY",
            "ALTER TABLE public.chat_messages ENABLE ROW LEVEL SECURITY",
            "GRANT SELECT ON public.chat_messages TO authenticated",
        ):
            self.assertIn(fragment, self.sql)


if __name__ == "__main__":
    unittest.main()
