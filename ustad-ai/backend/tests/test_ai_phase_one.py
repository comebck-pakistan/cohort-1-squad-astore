import os
import json
import unittest
from concurrent.futures import TimeoutError as FutureTimeoutError
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

os.environ.setdefault("SUPABASE_URL", "https://example.supabase.co")

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth import get_current_user
from app.database import Base
from app.main import app
from app.models import Question, TestAnswer, TestAttempt
from app.routes import dashboard, get_db, insights
from app.services.ai_service import (
    AIUnavailableError,
    AI_TIMEOUT_SECONDS,
    DEFAULT_MODEL,
    DEFAULT_FALLBACK_MODEL,
    DEFAULT_OPENAI_FALLBACK_MODEL,
    GenerationResult,
    MAX_OUTPUT_TOKENS,
    ProviderFailure,
    SYSTEM_PROMPT,
    TRUNCATION_NOTICE,
    _call_with_limited_retry,
    _generate_complete_answer,
    _generate_with_fallback,
    _generate_openai_once,
    _generate_with_provider_fallback,
    _generation_config_for_model,
    _provider_error_category,
    _result_from_response,
    _safe_provider_error_fields,
    _thinking_config_for_model,
    generate_with_context,
)
from app.services.analytics_service import calculate_performance_analytics
from app.services.student_context import MAX_CONTEXT_CHARACTERS, build_student_context


class AIPhaseOneTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        cls.Session = sessionmaker(bind=cls.engine)

    def setUp(self):
        Base.metadata.drop_all(self.engine)
        Base.metadata.create_all(self.engine)
        self.db = self.Session()
        self.user = {"id": "11111111-1111-1111-1111-111111111111", "email": "private@example.com"}
        self.other_user = {"id": "22222222-2222-2222-2222-222222222222"}
        self.questions = {
            "mechanics": self._question("Physics", "Mechanics"),
            "electricity": self._question("Physics", "Current Electricity"),
            "genetics": self._question("Biology", "Genetics"),
        }

    def tearDown(self):
        app.dependency_overrides.clear()
        self.db.close()

    def _question(self, subject, topic):
        question = Question(
            subject=subject,
            topic=topic,
            question=f"A question about {topic}",
            option_a="A",
            option_b="B",
            option_c="C",
            option_d="D",
            correct_option=0,
        )
        self.db.add(question)
        self.db.flush()
        return question

    def _attempt(self, user, submitted_at, answers):
        score = sum(is_correct for _, is_correct in answers)
        attempt = TestAttempt(
            user_id=user["id"],
            subject="Physics",
            score=score,
            total_questions=len(answers),
            submitted_at=submitted_at,
        )
        self.db.add(attempt)
        self.db.flush()
        for question, is_correct in answers:
            self.db.add(
                TestAnswer(
                    attempt_id=attempt.id,
                    question_id=question.id,
                    selected_option=0 if is_correct else 1,
                    correct_option=0,
                    is_correct=is_correct,
                )
            )
        self.db.commit()
        return attempt

    def _client(self, authenticated=True):
        app.dependency_overrides[get_db] = lambda: self.db
        if authenticated:
            app.dependency_overrides[get_current_user] = lambda: self.user
        return TestClient(app)

    def test_subject_topic_accuracy_recent_order_and_owner_isolation(self):
        now = datetime.now(timezone.utc)
        older = self._attempt(
            self.user,
            now - timedelta(days=1),
            [(self.questions["mechanics"], True), (self.questions["mechanics"], False)],
        )
        newer = self._attempt(
            self.user,
            now,
            [(self.questions["electricity"], False), (self.questions["mechanics"], True)],
        )
        self._attempt(
            self.other_user,
            now + timedelta(days=1),
            [(self.questions["genetics"], True)] * 5,
        )

        analytics = calculate_performance_analytics(self.db, self.user["id"])

        self.assertEqual(analytics.overall["tests_taken"], 2)
        self.assertEqual(analytics.overall["total_answered"], 4)
        self.assertEqual(analytics.overall["total_correct"], 2)
        self.assertEqual(analytics.overall["overall_question_accuracy"], 50.0)
        self.assertEqual(analytics.subjects[0]["accuracy"], 50.0)
        mechanics = next(item for item in analytics.topics if item["topic"] == "Mechanics")
        self.assertEqual((mechanics["attempted"], mechanics["correct"], mechanics["accuracy"]), (3, 2, 66.7))
        self.assertEqual([item["attempt_id"] for item in analytics.recent_performance], [newer.id, older.id])
        self.assertNotIn("Biology", [item["subject"] for item in analytics.subjects])

    def test_weak_topic_rule_is_deterministic_and_excludes_low_samples(self):
        now = datetime.now(timezone.utc)
        self._attempt(self.user, now, [(self.questions["mechanics"], False)] * 3)
        self._attempt(self.user, now, [(self.questions["electricity"], False)] * 4)
        self._attempt(self.user, now, [(self.questions["genetics"], False)])

        analytics = calculate_performance_analytics(self.db, self.user["id"])

        # Equal accuracy is resolved by larger sample size, then stable names.
        self.assertEqual(
            [item["topic"] for item in analytics.weak_topics],
            ["Current Electricity", "Mechanics"],
        )
        self.assertEqual([item["topic"] for item in analytics.insufficient_data_topics], ["Genetics"])
        self.assertTrue(all(item["attempted"] >= 3 for item in analytics.weak_topics))

    def test_average_test_score_and_overall_question_accuracy_are_distinct(self):
        now = datetime.now(timezone.utc)
        self._attempt(self.user, now, [(self.questions["mechanics"], True)])
        self._attempt(
            self.user,
            now - timedelta(minutes=1),
            [(self.questions["electricity"], False)] * 9,
        )

        dashboard_result = dashboard(self.db, self.user)
        analytics = calculate_performance_analytics(self.db, self.user["id"])

        # Mean test percentage: (100% + 0%) / 2 = 50%.
        self.assertEqual(dashboard_result.average_score, 50.0)
        # Question-weighted accuracy: 1 correct / 10 answered = 10%.
        self.assertEqual(analytics.overall["overall_question_accuracy"], 10.0)

    def test_api_and_ai_context_share_exact_weak_topic_values(self):
        self._attempt(
            self.user,
            datetime.now(timezone.utc),
            [(self.questions["mechanics"], False)] * 3,
        )
        analytics = calculate_performance_analytics(self.db, self.user["id"])
        api_response = insights(self.db, self.user)
        context = json.loads(build_student_context(analytics))

        self.assertEqual(api_response["weak_topics"], analytics.weak_topics)
        self.assertEqual(context["reliable_weak_topics"], api_response["weak_topics"])

    def test_zero_history_and_context_are_safe_bounded_and_pii_free(self):
        analytics = calculate_performance_analytics(self.db, self.user["id"])
        self.assertEqual(analytics.overall["tests_taken"], 0)
        self.assertEqual(analytics.weak_topics, [])
        self.assertEqual(analytics.recent_performance, [])

        context = build_student_context(analytics)
        self.assertIn("not completed enough tests", context)
        self.assertNotIn(self.user["email"], context)
        self.assertLessEqual(len(context), MAX_CONTEXT_CHARACTERS)

    def test_chat_requires_auth_and_authenticated_chat_uses_owner_context(self):
        unauthenticated = self._client(authenticated=False)
        self.assertEqual(unauthenticated.post("/chat", json={"message": "How am I doing?"}).status_code, 401)

        self._attempt(
            self.user,
            datetime.now(timezone.utc),
            [(self.questions["mechanics"], True)] * 3,
        )
        self._attempt(
            self.other_user,
            datetime.now(timezone.utc),
            [(self.questions["genetics"], False)] * 4,
        )
        captured = {}

        def fake_generate(context, message):
            captured["context"] = context
            captured["message"] = message
            return "You are doing well in the available Physics sample."

        with patch("app.routes.generate_with_context", side_effect=fake_generate):
            response = self._client().post("/chat", json={"message": "How am I doing?"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(captured["message"], "How am I doing?")
        self.assertIn("Physics", captured["context"])
        self.assertNotIn("Genetics", captured["context"])
        self.assertNotIn(self.user["email"], captured["context"])

    def test_insights_requires_auth_and_is_owner_scoped(self):
        self.assertEqual(self._client(authenticated=False).get("/insights").status_code, 401)
        self._attempt(
            self.other_user,
            datetime.now(timezone.utc),
            [(self.questions["genetics"], False)] * 4,
        )
        response = self._client().get("/insights")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["overall"]["tests_taken"], 0)

    def test_missing_configuration_and_provider_failure_are_stable(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(AIUnavailableError):
                generate_with_context("safe context", "hello")

        with patch("app.routes.generate_with_context", side_effect=AIUnavailableError("secret provider detail")):
            response = self._client().post("/chat", json={"message": "hello"})
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {"detail": "AI tutor is temporarily unavailable"})
        self.assertNotIn("secret", response.text)

    def test_empty_response_is_rejected_and_max_tokens_preserves_partial_text(self):
        stopped = SimpleNamespace(name="STOP")
        max_tokens = SimpleNamespace(name="MAX_TOKENS")
        with self.assertRaises(AIUnavailableError):
            _result_from_response(
                SimpleNamespace(candidates=[SimpleNamespace(finish_reason=stopped)], text=" ")
            )
        result = _result_from_response(
            SimpleNamespace(
                candidates=[SimpleNamespace(finish_reason=max_tokens)],
                text="A visibly chopped answer",
                usage_metadata=SimpleNamespace(
                    prompt_token_count=100,
                    candidates_token_count=1200,
                    thoughts_token_count=200,
                ),
            )
        )
        self.assertEqual(result.text, "A visibly chopped answer")
        self.assertEqual(result.finish_reason, "MAX_TOKENS")
        self.assertEqual(result.thought_tokens, 200)

    def test_complete_response_does_not_request_continuation(self):
        complete = GenerationResult("Complete answer.", "STOP")
        with patch("app.services.ai_service._call_with_limited_retry", return_value=complete) as call:
            answer = _generate_complete_answer("key", "model", "context", "message")
        self.assertEqual(answer, "Complete answer.")
        self.assertEqual(call.call_count, 1)

    def test_max_tokens_gets_one_stitched_continuation(self):
        partial = GenerationResult("First sentence. The next", "MAX_TOKENS")
        continuation = GenerationResult("step is to revise mechanics.", "STOP")
        with patch(
            "app.services.ai_service._call_with_limited_retry",
            side_effect=[partial, continuation],
        ) as call:
            answer = _generate_complete_answer("key", "model", "context", "message")
        self.assertEqual(answer, "First sentence. The next step is to revise mechanics.")
        self.assertEqual(call.call_count, 2)
        self.assertEqual(call.call_args_list[1].kwargs["continuation_from"], partial.text)

    def test_continuation_never_recurses_and_second_truncation_is_returned(self):
        partial = GenerationResult("Part one.", "MAX_TOKENS")
        still_partial = GenerationResult("Part two", "MAX_TOKENS")
        with patch(
            "app.services.ai_service._call_with_limited_retry",
            side_effect=[partial, still_partial],
        ) as call:
            answer = _generate_complete_answer("key", "model", "context", "message")
        self.assertEqual(call.call_count, 2)
        self.assertIn("Part one. Part two", answer)
        self.assertTrue(answer.endswith(TRUNCATION_NOTICE))

    def test_continuation_failure_returns_usable_partial_with_notice(self):
        partial = GenerationResult("Useful partial answer.", "MAX_TOKENS")
        with patch(
            "app.services.ai_service._call_with_limited_retry",
            side_effect=[partial, ProviderFailure("transient_provider", "ServerError")],
        ):
            answer = _generate_complete_answer("key", "model", "context", "message")
        self.assertEqual(answer, partial.text + TRUNCATION_NOTICE)

    def test_transient_provider_failure_retries_once_only(self):
        with (
            patch("app.services.ai_service._generate_once", side_effect=[ConnectionError(), "answer"]) as generate,
            patch("app.services.ai_service.time.sleep"),
        ):
            self.assertEqual(_call_with_limited_retry("key", "model", "context", "message"), "answer")
        self.assertEqual(generate.call_count, 2)

        from google.genai import errors

        category, retryable = _provider_error_category(
            errors.ClientError(400, {"error": {"status": "INVALID_ARGUMENT"}})
        )
        self.assertEqual((category, retryable), ("invalid_request_configuration", False))

        category, retryable = _provider_error_category(
            errors.ClientError(401, {"error": {"status": "UNAUTHENTICATED"}})
        )
        self.assertEqual((category, retryable), ("authentication", False))

        with (
            patch("app.services.ai_service._generate_once", side_effect=ConnectionError()) as generate,
            patch("app.services.ai_service.time.sleep"),
        ):
            with self.assertRaises(ProviderFailure):
                _call_with_limited_retry("key", "model", "context", "message")
        self.assertEqual(generate.call_count, 2)

    def test_true_initial_provider_failure_is_not_treated_as_a_completion(self):
        failure = ProviderFailure("invalid_request_configuration", "ClientError")
        with patch("app.services.ai_service._call_with_limited_retry", side_effect=failure):
            with self.assertRaises(ProviderFailure):
                _generate_complete_answer("key", "model", "context", "message")

    def test_supported_gemini_3_models_use_same_low_thinking_config(self):
        from google.genai import types

        self.assertEqual(DEFAULT_MODEL, "gemini-3.5-flash")
        for model in (DEFAULT_MODEL, "gemini-3.6-flash"):
            config = _generation_config_for_model(model, types)
            serialized = config.model_dump(by_alias=True, exclude_none=True)
            self.assertEqual(serialized["maxOutputTokens"], 2800)
            self.assertEqual(serialized["thinkingConfig"], {"thinkingLevel": "LOW"})
            self.assertNotIn("thinkingBudget", serialized["thinkingConfig"])
            self.assertNotIn("temperature", serialized)
            self.assertNotIn("candidateCount", serialized)
            self.assertEqual(serialized["systemInstruction"], SYSTEM_PROMPT)

        with self.assertRaises(ValueError):
            _thinking_config_for_model("gemini-2.5-flash", types)

    def test_primary_success_does_not_use_fallback(self):
        with patch(
            "app.services.ai_service._generate_complete_answer",
            return_value="Primary answer",
        ) as generate:
            answer = _generate_with_fallback(
                "key", DEFAULT_MODEL, None, "ctx", "msg"
            )
        self.assertEqual(answer, "Primary answer")
        self.assertEqual(generate.call_count, 1)
        self.assertEqual(generate.call_args.args[1], DEFAULT_MODEL)

    def test_rate_limit_and_transient_provider_use_fallback_once(self):
        for category in ("rate_limit", "transient_provider", "transient_network"):
            with self.subTest(category=category):
                with patch(
                    "app.services.ai_service._generate_complete_answer",
                    side_effect=[ProviderFailure(category, "APIError"), "Fallback answer"],
                ) as generate:
                    answer = _generate_with_fallback(
                        "key", DEFAULT_MODEL, "gemini-3.6-flash", "ctx", "msg"
                    )
                self.assertEqual(answer, "Fallback answer")
                self.assertEqual(generate.call_count, 2)
                self.assertEqual(generate.call_args_list[1].args[1], "gemini-3.6-flash")
                self.assertFalse(generate.call_args_list[1].kwargs["allow_initial_retry"])

    def test_invalid_request_and_auth_do_not_use_fallback(self):
        for category in ("invalid_request_configuration", "authentication"):
            with self.subTest(category=category):
                failure = ProviderFailure(category, "ClientError")
                with patch(
                    "app.services.ai_service._generate_complete_answer",
                    side_effect=failure,
                ) as generate:
                    with self.assertRaises(ProviderFailure):
                        _generate_with_fallback(
                            "key", DEFAULT_MODEL, "gemini-3.6-flash", "ctx", "msg"
                        )
                self.assertEqual(generate.call_count, 1)

    def test_gemini_success_never_calls_openai(self):
        with (
            patch(
                "app.services.ai_service._generate_with_fallback",
                return_value="Gemini answer",
            ),
            patch("app.services.ai_service._generate_openai_once") as openai_generate,
        ):
            answer = _generate_with_provider_fallback(
                "gemini-key",
                DEFAULT_MODEL,
                DEFAULT_FALLBACK_MODEL,
                "openai-key",
                DEFAULT_OPENAI_FALLBACK_MODEL,
                "student context",
                "English question",
            )
        self.assertEqual(answer, "Gemini answer")
        openai_generate.assert_not_called()

    def test_eligible_gemini_failures_use_openai_once(self):
        for category in ("rate_limit", "transient_provider", "transient_network"):
            with self.subTest(category=category):
                with (
                    patch(
                        "app.services.ai_service._generate_with_fallback",
                        side_effect=ProviderFailure(category, "GeminiError"),
                    ),
                    patch(
                        "app.services.ai_service._generate_openai_once",
                        return_value="OpenAI answer",
                    ) as openai_generate,
                ):
                    answer = _generate_with_provider_fallback(
                        "gemini-key",
                        DEFAULT_MODEL,
                        DEFAULT_FALLBACK_MODEL,
                        "openai-key",
                        DEFAULT_OPENAI_FALLBACK_MODEL,
                        "student context",
                        "English question",
                    )
                self.assertEqual(answer, "OpenAI answer")
                openai_generate.assert_called_once_with(
                    "openai-key",
                    DEFAULT_OPENAI_FALLBACK_MODEL,
                    "student context",
                    "English question",
                )

    def test_invalid_gemini_request_does_not_fall_through_to_openai(self):
        with (
            patch(
                "app.services.ai_service._generate_with_fallback",
                side_effect=ProviderFailure("invalid_request_configuration", "ClientError"),
            ),
            patch("app.services.ai_service._generate_openai_once") as openai_generate,
        ):
            with self.assertRaises(ProviderFailure):
                _generate_with_provider_fallback(
                    "gemini-key",
                    DEFAULT_MODEL,
                    DEFAULT_FALLBACK_MODEL,
                    "openai-key",
                    DEFAULT_OPENAI_FALLBACK_MODEL,
                    "student context",
                    "English question",
                )
        openai_generate.assert_not_called()

    def test_openai_uses_same_system_context_and_bounded_text_only_request(self):
        response = MagicMock(output_text="Answer [Source 1]", status="completed")
        client = MagicMock()
        client.responses.create.return_value = response
        with patch("openai.OpenAI", return_value=client) as openai_client:
            answer = _generate_openai_once(
                "openai-key",
                DEFAULT_OPENAI_FALLBACK_MODEL,
                "student and RAG context",
                "Roman Urdu question",
            )

        self.assertEqual(answer, "Answer [Source 1]")
        openai_client.assert_called_once_with(
            api_key="openai-key",
            timeout=AI_TIMEOUT_SECONDS,
            max_retries=0,
        )
        request = client.responses.create.call_args.kwargs
        self.assertEqual(request["model"], "gpt-5-mini")
        self.assertEqual(request["instructions"], SYSTEM_PROMPT)
        self.assertIn("student and RAG context", request["input"])
        self.assertIn("Roman Urdu question", request["input"])
        self.assertEqual(request["max_output_tokens"], MAX_OUTPUT_TOKENS)
        self.assertFalse(request["store"])
        self.assertNotIn("tools", request)

    def test_gemini_and_openai_unavailable_maps_to_stable_failure(self):
        with (
            patch.dict(
                os.environ,
                {
                    "GEMINI_API_KEY": "gemini-key",
                    "OPENAI_API_KEY": "openai-key",
                },
                clear=True,
            ),
            patch(
                "app.services.ai_service._generate_with_fallback",
                side_effect=ProviderFailure("rate_limit", "GeminiError"),
            ),
            patch(
                "app.services.ai_service._generate_openai_once",
                side_effect=ProviderFailure("rate_limit", "OpenAIError", 429),
            ),
        ):
            with self.assertRaises(AIUnavailableError) as error:
                generate_with_context("student context", "question")
        self.assertEqual(str(error.exception), "provider_error")

    def test_both_models_rate_limited_fails_after_one_fallback(self):
        with patch(
            "app.services.ai_service._generate_complete_answer",
            side_effect=[
                ProviderFailure("rate_limit", "ClientError"),
                ProviderFailure("rate_limit", "ClientError"),
            ],
        ) as generate:
            with self.assertRaises(ProviderFailure) as error:
                _generate_with_fallback(
                    "key", DEFAULT_MODEL, "gemini-3.6-flash", "ctx", "msg"
                )
        self.assertEqual(error.exception.category, "rate_limit")
        self.assertEqual(generate.call_count, 2)

    def test_missing_or_same_model_fallback_does_not_make_an_extra_call(self):
        for fallback_model in (None, "", DEFAULT_MODEL):
            with self.subTest(fallback_model=fallback_model):
                with patch(
                    "app.services.ai_service._generate_complete_answer",
                    side_effect=ProviderFailure("rate_limit", "ClientError"),
                ) as generate:
                    with self.assertRaises(ProviderFailure):
                        _generate_with_fallback(
                            "key", DEFAULT_MODEL, fallback_model, "ctx", "msg"
                        )
                self.assertEqual(generate.call_count, 1)

    def test_generate_with_context_uses_reliable_default_fallback_policy(self):
        with (
            patch.dict(
                os.environ,
                {"GEMINI_API_KEY": "test-key", "GEMINI_MODEL": DEFAULT_MODEL},
                clear=True,
            ),
            patch(
                "app.services.ai_service._generate_with_fallback",
                return_value="Answer",
            ) as generate,
        ):
            self.assertEqual(generate_with_context("context", "message"), "Answer")
        self.assertEqual(DEFAULT_FALLBACK_MODEL, "gemini-3.5-flash")
        self.assertEqual(generate.call_args.args[2], DEFAULT_FALLBACK_MODEL)

    def test_english_request_survives_primary_quota_failure_via_default_fallback(self):
        with (
            patch.dict(
                os.environ,
                {"GEMINI_API_KEY": "test-key", "GEMINI_MODEL": "gemini-3.6-flash"},
                clear=True,
            ),
            patch(
                "app.services.ai_service._generate_complete_answer",
                side_effect=[ProviderFailure("rate_limit", "ClientError"), "English answer"],
            ) as generate,
        ):
            self.assertEqual(
                generate_with_context("Student has no test history.", "Explain velocity."),
                "English answer",
            )
        self.assertEqual(
            [call.args[1] for call in generate.call_args_list],
            ["gemini-3.6-flash", "gemini-3.5-flash"],
        )

    def test_provider_400_diagnostics_are_safe_and_specific(self):
        from google.genai import errors

        invalid = errors.ClientError(
            400,
            {"error": {"status": "INVALID_ARGUMENT", "message": "thinkingBudget is invalid"}},
        )
        self.assertEqual(
            _safe_provider_error_fields(invalid),
            (400, "INVALID_ARGUMENT", "thinkingBudget is invalid"),
        )

        secret = errors.ClientError(
            400,
            {
                "error": {
                    "status": "INVALID_ARGUMENT",
                    "message": "API key: AIzaExampleSecretValue123456789",
                }
            },
        )
        self.assertNotIn("AIzaExample", str(_safe_provider_error_fields(secret)))

    def test_outer_timeout_maps_to_stable_ai_unavailable(self):
        class TimedOutFuture:
            def result(self, timeout):
                raise FutureTimeoutError()

            def cancel(self):
                return True

        executor = SimpleNamespace(
            submit=lambda *args: TimedOutFuture(),
            shutdown=lambda **kwargs: None,
        )
        with (
            patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}),
            patch("app.services.ai_service.ThreadPoolExecutor", return_value=executor),
        ):
            with self.assertRaises(AIUnavailableError) as error:
                generate_with_context("context", "message")
        self.assertEqual(str(error.exception), "timeout")

    def test_prompt_defaults_to_prioritized_concise_answers(self):
        self.assertEqual(MAX_OUTPUT_TOKENS, 2800)
        self.assertEqual(AI_TIMEOUT_SECONDS, 60)
        self.assertIn("2-4 most important supporting facts", SYSTEM_PROMPT)
        self.assertIn("explicitly requests a detailed", SYSTEM_PROMPT)

    def test_prompt_preserves_english_for_english_current_message(self):
        self.assertIn("English: answer in English.", SYSTEM_PROMPT)
        self.assertIn("CURRENT USER MESSAGE", SYSTEM_PROMPT)

    def test_prompt_matches_urdu_script(self):
        self.assertIn("Urdu script: answer naturally in Urdu script.", SYSTEM_PROMPT)

    def test_prompt_matches_roman_urdu(self):
        self.assertIn("Roman Urdu: answer naturally in Roman Urdu.", SYSTEM_PROMPT)

    def test_prompt_matches_mixed_urdu_and_english(self):
        self.assertIn(
            "Mixed Urdu and English: use a natural similar mix where appropriate.",
            SYSTEM_PROMPT,
        )
        self.assertIn("technical MDCAT terms in English", SYSTEM_PROMPT)

    def test_chat_message_length_is_bounded(self):
        response = self._client().post("/chat", json={"message": "x" * 4001})
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
