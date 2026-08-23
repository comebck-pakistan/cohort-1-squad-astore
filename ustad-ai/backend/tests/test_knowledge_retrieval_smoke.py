import unittest

from app.services.retrieval_service import KnowledgeRetrievalResult
from knowledge_retrieval_smoke import PREVIEW_CHARACTERS, build_parser, format_result


class KnowledgeRetrievalSmokeTests(unittest.TestCase):
    def test_defaults_and_optional_arguments(self):
        defaults = build_parser().parse_args(["What is electrostatics?"])
        self.assertEqual(defaults.limit, 5)
        self.assertEqual(defaults.minimum_similarity, 0.55)

        filtered = build_parser().parse_args(
            [
                "What is electrostatics?",
                "--subject",
                "Physics",
                "--topic",
                "Electrostatics",
                "--limit",
                "3",
                "--minimum-similarity",
                "0.62",
            ]
        )
        self.assertEqual(filtered.subject, "Physics")
        self.assertEqual(filtered.topic, "Electrostatics")
        self.assertEqual(filtered.limit, 3)
        self.assertEqual(filtered.minimum_similarity, 0.62)

    def test_result_format_is_bounded_and_contains_source_metadata(self):
        result = KnowledgeRetrievalResult(
            chunk_id="chunk",
            document_id="document",
            document_title="PMDC MDCAT Uniform Curriculum 2025",
            source_type="syllabus",
            publisher="PMDC",
            edition="2025",
            source_reference="PMDC curriculum",
            subject="Physics",
            topic="Electrostatics",
            chapter="Physics",
            section="Electrostatics",
            page_start=12,
            page_end=13,
            content="word " * 300,
            similarity=0.73456,
        )
        formatted = format_result(1, result)
        self.assertIn("Rank: 1", formatted)
        self.assertIn("Similarity: 0.7346", formatted)
        self.assertIn("PMDC MDCAT Uniform Curriculum 2025", formatted)
        self.assertIn("Subject/topic: Physics · Electrostatics", formatted)
        self.assertIn("Pages: 12-13", formatted)
        preview = formatted.split("Preview: ", 1)[1]
        self.assertLessEqual(len(preview), PREVIEW_CHARACTERS)
        self.assertTrue(preview.endswith("…"))


if __name__ == "__main__":
    unittest.main()
