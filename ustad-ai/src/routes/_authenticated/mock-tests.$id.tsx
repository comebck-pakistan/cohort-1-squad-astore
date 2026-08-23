import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { useEffect, useState } from "react";

import { startTest, submitTest } from "@/lib/api";

import TestHeader from "@/components/exam/TestHeader";
import ProgressBar from "@/components/exam/ProgressBar";
import QuestionCard from "@/components/exam/QuestionCard";
import QuestionNavigator from "@/components/exam/QuestionNavigator";
import OptionButton from "@/components/exam/OptionButton";

export const Route = createFileRoute("/_authenticated/mock-tests/$id")({
  validateSearch: (search: Record<string, unknown>) => ({
    count: typeof search.count === "number" ? search.count : Number(search.count ?? 10),

    timeLimit:
      typeof search.timeLimit === "number" ? search.timeLimit : Number(search.timeLimit ?? 20),

    topic: typeof search.topic === "string" ? search.topic : undefined,
  }),

  head: () => ({
    meta: [
      {
        title: "Take Test • Ustad AI",
      },
    ],
  }),

  component: TakeTest,
});

type Question = {
  id: number;
  subject: string;
  topic: string;

  question: string;

  option_a: string;
  option_b: string;
  option_c: string;
  option_d: string;
};

function TakeTest() {
  const { id } = Route.useParams();
  const { count, timeLimit, topic } = Route.useSearch();
  const navigate = useNavigate();

  const [questions, setQuestions] = useState<Question[]>([]);
  const [answers, setAnswers] = useState<number[]>([]);

  const [currentQuestion, setCurrentQuestion] = useState(0);

  const [loading, setLoading] = useState(true);

  const [saving, setSaving] = useState(false);

  const [timeLeft, setTimeLeft] = useState(0);

  useEffect(() => {
    async function loadTest() {
      try {
        const response = await startTest(id, count, topic);

        console.log("Test subject:", id);
        console.log("Question count:", count);
        console.log("Time limit:", timeLimit);
        console.log("Questions returned:", response);

        setQuestions(response);
        setAnswers(new Array(response.length).fill(-1));
        setTimeLeft(timeLimit * 60);
      } catch (err) {
        console.error("Failed to load test:", err);
      } finally {
        setLoading(false);
      }
    }

    loadTest();
  }, [id, count, topic, timeLimit]);

  useEffect(() => {
    if (loading) return;

    const timer = setInterval(() => {
      setTimeLeft((seconds) => Math.max(seconds - 1, 0));
    }, 1000);

    return () => clearInterval(timer);
  }, [loading]);

  useEffect(() => {
    if (timeLeft === 0 && !loading) {
      handleSubmit();
    }
    // The timer reaching zero is the only trigger; handleSubmit guards duplicate saves.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [timeLeft]);

  async function handleSubmit() {
    if (saving) return;

    setSaving(true);

    try {
      const payload = {
        subject: id === "full" ? "Full Mock Test" : id,
        answers: answers.map((answer, index) => ({
          question_id: questions[index].id,
          selected_option: answer,
        })),
      };

      // Step 1: Submit the test and create the attempt
      const submissionResponse = await submitTest(payload);

      console.log("SUBMISSION RESPONSE:", submissionResponse);

      // Step 2: Get the attempt ID created by the backend
      const attemptId = submissionResponse.attempt_id;

      if (!attemptId) {
        throw new Error("No attempt ID returned after submitting test.");
      }

      await navigate({
        to: "/results/$attemptId",
        params: { attemptId: String(attemptId) },
      });
    } catch (err) {
      console.error("Failed to submit test or load results:", err);
    } finally {
      setSaving(false);
    }
  }

  if (loading) {
    return (
      <div className="flex h-[60vh] items-center justify-center">
        <p className="text-slate-500">Loading your test...</p>
      </div>
    );
  }

  if (!questions.length) {
    return (
      <div className="flex min-h-[50vh] items-center justify-center">
        <div className="text-center">
          <h2 className="text-xl font-semibold text-slate-900 dark:text-white">
            No questions available
          </h2>

          <p className="mt-2 text-slate-500 dark:text-slate-400">
            There are currently no questions available for{" "}
            {id === "full" ? "the full mock test" : id}.
          </p>

          <button
            type="button"
            onClick={() => navigate({ to: "/mock-tests" })}
            className="mt-6 rounded-xl bg-blue-600 px-5 py-3 font-semibold text-white hover:bg-blue-700"
          >
            Back to Tests
          </button>
        </div>
      </div>
    );
  }

  if (questions.length === 0) {
    return (
      <div className="flex min-h-[60vh] items-center justify-center">
        <div className="text-center">
          <h2 className="text-xl font-bold text-slate-900 dark:text-white">
            No questions available
          </h2>

          <p className="mt-2 text-slate-500 dark:text-slate-400">
            We couldn't find any questions for this test.
          </p>

          <button
            type="button"
            onClick={() => navigate({ to: "/mock-tests" })}
            className="mt-6 rounded-2xl bg-blue-600 px-6 py-3 font-semibold text-white hover:bg-blue-700"
          >
            Back to Tests
          </button>
        </div>
      </div>
    );
  }

  const question = questions[currentQuestion];

  const percentage = ((currentQuestion + 1) / questions.length) * 100;

  return (
    <div className="mx-auto flex w-full max-w-7xl flex-col gap-8 px-4 pt-4 sm:px-6 sm:pt-6">
      {/* ---------- Header ---------- */}

      <TestHeader
        title={id === "full" ? "Full Mock Test" : `${id} Test`}
        exam="MDCAT"
        totalQuestions={questions.length}
        answeredQuestions={answers.filter((a) => a !== -1).length}
        timeLeft={`${String(Math.floor(timeLeft / 60)).padStart(2, "0")}:${String(timeLeft % 60).padStart(2, "0")}`}
      />

      {/* ---------- Progress ---------- */}

      <ProgressBar value={percentage} current={currentQuestion + 1} total={questions.length} />

      {/* ---------- Main Content ---------- */}

      <div className="grid gap-8 lg:grid-cols-[1fr_300px]">
        {/* ================= LEFT ================= */}

        <div className="space-y-8">
          <QuestionCard
            questionNumber={currentQuestion + 1}
            totalQuestions={questions.length}
            subject={question.subject}
            topic={question.topic}
            question={question.question}
          >
            <div className="mt-8 space-y-4">
              <OptionButton
                letter="A"
                text={question.option_a}
                selected={answers[currentQuestion] === 0}
                onClick={() =>
                  setAnswers((prev) => {
                    const next = [...prev];
                    next[currentQuestion] = 0;
                    return next;
                  })
                }
              />

              <OptionButton
                letter="B"
                text={question.option_b}
                selected={answers[currentQuestion] === 1}
                onClick={() =>
                  setAnswers((prev) => {
                    const next = [...prev];
                    next[currentQuestion] = 1;
                    return next;
                  })
                }
              />

              <OptionButton
                letter="C"
                text={question.option_c}
                selected={answers[currentQuestion] === 2}
                onClick={() =>
                  setAnswers((prev) => {
                    const next = [...prev];
                    next[currentQuestion] = 2;
                    return next;
                  })
                }
              />

              <OptionButton
                letter="D"
                text={question.option_d}
                selected={answers[currentQuestion] === 3}
                onClick={() =>
                  setAnswers((prev) => {
                    const next = [...prev];
                    next[currentQuestion] = 3;
                    return next;
                  })
                }
              />
            </div>
          </QuestionCard>

          {/* Navigation Buttons */}

          <div className="mt-12 mb-12 flex items-center justify-between">
            <button
              onClick={() => setCurrentQuestion((q) => Math.max(0, q - 1))}
              disabled={currentQuestion === 0}
              className="rounded-2xl border border-slate-300 px-6 py-3 font-medium transition hover:bg-slate-100 disabled:cursor-not-allowed disabled:opacity-40 dark:border-slate-700 dark:hover:bg-slate-800"
            >
              Previous
            </button>

            {currentQuestion === questions.length - 1 ? (
              <button
                onClick={handleSubmit}
                disabled={saving || answers.includes(-1)}
                className="rounded-2xl bg-blue-600 px-7 py-3 font-semibold text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {saving ? "Submitting..." : "Submit Test"}
              </button>
            ) : (
              <button
                disabled={answers[currentQuestion] === -1}
                onClick={() => setCurrentQuestion((q) => Math.min(questions.length - 1, q + 1))}
                className="rounded-2xl bg-blue-600 px-7 py-3 font-semibold text-white transition hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                Next Question
              </button>
            )}
          </div>
        </div>

        {/* ================= RIGHT ================= */}

        <QuestionNavigator
          totalQuestions={questions.length}
          currentQuestion={currentQuestion}
          answers={answers}
          onSelectQuestion={(index) => setCurrentQuestion(index)}
        />
      </div>
    </div>
  );
}
