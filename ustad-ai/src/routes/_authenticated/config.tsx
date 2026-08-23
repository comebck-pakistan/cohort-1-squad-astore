import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import {
  ArrowLeft,
  BookOpen,
  Brain,
  Trophy,
  Clock3,
  HelpCircle,
} from "lucide-react";

import SectionHeader from "@/components/dashboard/SectionHeader";
import { getSubjects, getTopics } from "@/lib/api";



type TestType = "subject" | "topic" | "full";

export const Route = createFileRoute("/_authenticated/config")({
  validateSearch: (search: Record<string, unknown>) => {
    const type = search.type;

    return {
      type:
        type === "topic" ||
        type === "full" ||
        type === "subject"
          ? (type as TestType)
          : "subject",
    };
  },

  head: () => ({
    meta: [
      {
        title: "Test Configuration • Ustad AI",
      },
    ],
  }),

  component: TestConfiguration,
});

function TestConfiguration() {
  const navigate = useNavigate();
  const { type } = Route.useSearch();

  const testType: TestType = type;

  const [topics, setTopics] = useState<string[]>([]);
  const [topic, setTopic] = useState("");
  const [loadingTopics, setLoadingTopics] = useState(false);

  const [subjects, setSubjects] = useState<string[]>([]);
  const [loadingSubjects, setLoadingSubjects] = useState(true);

  const [subject, setSubject] = useState("");
  const [questionCount, setQuestionCount] = useState("10");
  const [timeLimit, setTimeLimit] = useState("20");

  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function loadSubjects() {
      try {
        const data = await getSubjects();

        setSubjects(data);

        if (data.length > 0) {
          setSubject(data[0]);
        }
      } catch (err) {
        console.error(err);
        setError("Unable to load subjects. Please try again.");
      } finally {
        setLoadingSubjects(false);
      }
    }

    loadSubjects();
  }, []);

  useEffect(() => {
    if (testType !== "topic" || !subject) {
      setTopics([]);
      setTopic("");
      return;
    }

    async function loadTopics() {
      try {
        setLoadingTopics(true);

        const data = await getTopics(subject);

        setTopics(data);

        if (data.length > 0) {
          setTopic(data[0]);
        } else {
          setTopic("");
        }
      } catch (err) {
        console.error(err);
        setTopics([]);
        setTopic("");
        setError("Unable to load topics. Please try again.");
      } finally {
        setLoadingTopics(false);
      }
    }

    loadTopics();
  }, [subject, testType]);

  const title =
    testType === "subject"
      ? "Subject Test"
      : testType === "topic"
        ? "Topic Test"
        : "Full Mock Test";

  const description =
    testType === "subject"
      ? "Practice MCQs from one subject."
      : testType === "topic"
        ? "Focus your practice on a specific topic."
        : "Simulate the complete MDCAT experience.";

  const Icon =
    testType === "subject"
      ? BookOpen
      : testType === "topic"
        ? Brain
        : Trophy;

 function handleStartTest() {
  setError(null);

  if (testType !== "full" && !subject) {
    setError("Please select a subject.");
    return;
  }

  if (testType === "topic" && !topic) {
    setError("Please select a topic.");
    return;
  }

  const count = testType === "full" ? 180 : Number(questionCount);
  const minutes = testType === "full" ? 180 : Number(timeLimit);

  if (!count || count < 1) {
    setError("Please select a valid number of questions.");
    return;
  }

  if (!minutes || minutes < 1) {
    setError("Please select a valid time limit.");
    return;
  }

  if (testType === "subject") {
    navigate({
      to: "/mock-tests/$id",
      params: {
        id: subject,
      },
      search: {
        count,
        timeLimit: minutes,
        topic: undefined,
      },
    });

    return;
  }

  if (testType === "topic") {
    navigate({
      to: "/mock-tests/$id",
      params: {
        id: subject,
      },
      search: {
        count,
        timeLimit: minutes,
        topic,
      },
    });

    return;
  }
  if (testType === "full") {
    navigate({
      to: "/mock-tests/$id",
      params: {
        id: "full",
      },
      search: {
        count,
        timeLimit: minutes,
        topic: undefined,
      },
    });

    return;
  }

}
  return (
    <div className="mx-auto w-full max-w-4xl">
      <button
        type="button"
        onClick={() => {
          window.location.href = "/mock-tests";
        }}
        className="mb-6 inline-flex items-center gap-2 text-sm font-medium text-slate-500 transition hover:text-slate-900 dark:text-slate-400 dark:hover:text-white"
      >
        <ArrowLeft size={16} />
        Back to tests
      </button>

      <SectionHeader
        title="Configure Your Test"
        description="Choose how you want to practice before starting."
      />

      <div className="mt-8 overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900">
        {/* Header */}

        <div className="border-b border-slate-200 bg-slate-50 px-8 py-7 dark:border-slate-800 dark:bg-slate-800/40">
          <div className="flex items-center gap-4">
            <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-blue-50 text-blue-600 dark:bg-blue-500/10 dark:text-blue-300">
              <Icon size={28} />
            </div>

            <div>
              <p className="text-sm font-semibold uppercase tracking-wide text-blue-600 dark:text-blue-400">
                {title}
              </p>

              <h1 className="mt-1 text-2xl font-bold text-slate-900 dark:text-white">
                Configure {title}
              </h1>
            </div>
          </div>

          <p className="mt-5 max-w-2xl leading-7 text-slate-600 dark:text-slate-400">
            {description}
          </p>
        </div>

        {/* Configuration */}

        <div className="space-y-7 p-8">
          {/* Subject */}

          {testType === "subject" && (
            <div>
              <label
                htmlFor="subject"
                className="mb-2 block text-sm font-semibold text-slate-900 dark:text-white"
              >
                Subject
              </label>

              {loadingSubjects ? (
                <div className="flex h-12 items-center rounded-xl border border-slate-200 px-4 text-sm text-slate-500 dark:border-slate-700 dark:text-slate-400">
                  Loading subjects...
                </div>
              ) : (
                <select
                  id="subject"
                  value={subject}
                  onChange={(e) => setSubject(e.target.value)}
                  className="h-12 w-full rounded-xl border border-slate-200 bg-white px-4 text-sm font-medium text-slate-900 outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 dark:border-slate-700 dark:bg-slate-900 dark:text-white"
                >
                  {subjects.map((item) => (
                    <option key={item} value={item}>
                      {item}
                    </option>
                  ))}
                </select>
              )}
            </div>
          )}

          {/* Topic */}

                    {/* Topic Test Configuration */}

          {testType === "topic" && (
            <>
              {/* Subject */}

              <div>
                <label
                  htmlFor="topicSubject"
                  className="mb-2 block text-sm font-semibold text-slate-900 dark:text-white"
                >
                  Subject
                </label>

                {loadingSubjects ? (
                  <div className="flex h-12 items-center rounded-xl border border-slate-200 px-4 text-sm text-slate-500 dark:border-slate-700 dark:text-slate-400">
                    Loading subjects...
                  </div>
                ) : (
                  <select
                    id="topicSubject"
                    value={subject}
                    onChange={(e) => setSubject(e.target.value)}
                    className="h-12 w-full rounded-xl border border-slate-200 bg-white px-4 text-sm font-medium text-slate-900 outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 dark:border-slate-700 dark:bg-slate-900 dark:text-white"
                  >
                    {subjects.map((item) => (
                      <option key={item} value={item}>
                        {item}
                      </option>
                    ))}
                  </select>
                )}
              </div>

              {/* Topic */}

              <div>
                <label
                  htmlFor="topic"
                  className="mb-2 block text-sm font-semibold text-slate-900 dark:text-white"
                >
                  Topic
                </label>

                {loadingTopics ? (
                  <div className="flex h-12 items-center rounded-xl border border-slate-200 px-4 text-sm text-slate-500 dark:border-slate-700 dark:text-slate-400">
                    Loading topics...
                  </div>
                ) : (
                  <select
                    id="topic"
                    value={topic}
                    onChange={(e) => setTopic(e.target.value)}
                    disabled={!subject || topics.length === 0}
                    className="h-12 w-full rounded-xl border border-slate-200 bg-white px-4 text-sm font-medium text-slate-900 outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 disabled:cursor-not-allowed disabled:bg-slate-50 disabled:text-slate-400 dark:border-slate-700 dark:bg-slate-900 dark:text-white dark:disabled:bg-slate-800"
                  >
                    {topics.length === 0 ? (
                      <option value="">No topics available</option>
                    ) : (
                      topics.map((item) => (
                        <option key={item} value={item}>
                          {item}
                        </option>
                      ))
                    )}
                  </select>
                )}
              </div>
            </>
          )}

          {/* Full mock information */}

          {testType === "full" && (
            <div className="rounded-2xl border border-amber-200 bg-amber-50 p-5 dark:border-amber-500/20 dark:bg-amber-500/5">
              <div className="flex items-center justify-between">
                <span className="text-sm text-amber-800 dark:text-amber-200">
                  Questions
                </span>

                <span className="font-semibold text-amber-900 dark:text-amber-100">
                  180
                </span>
              </div>

              <div className="mt-3 flex items-center justify-between">
                <span className="text-sm text-amber-800 dark:text-amber-200">
                  Subjects
                </span>

                <span className="font-semibold text-amber-900 dark:text-amber-100">
                  Mixed
                </span>
              </div>

              <div className="mt-3 flex items-center justify-between">
                <span className="text-sm text-amber-800 dark:text-amber-200">
                  Time
                </span>

                <span className="font-semibold text-amber-900 dark:text-amber-100">
                  180 minutes
                </span>
              </div>
            </div>
          )}

          {/* Number of questions */}

          {testType !== "full" && <div>
            <div className="mb-2 flex items-center gap-2">
              <label
                htmlFor="questionCount"
                className="block text-sm font-semibold text-slate-900 dark:text-white"
              >
                Number of questions
              </label>

              <div className="group relative">
                <HelpCircle size={15} className="text-slate-400" />

                <div className="pointer-events-none absolute bottom-full left-1/2 mb-2 hidden w-56 -translate-x-1/2 rounded-lg bg-slate-900 px-3 py-2 text-xs text-white shadow-lg group-hover:block">
                  Choose how many MCQs you want in this test.
                </div>
              </div>
            </div>

            <select
              id="questionCount"
              value={questionCount}
              onChange={(e) => setQuestionCount(e.target.value)}
              className="h-12 w-full rounded-xl border border-slate-200 bg-white px-4 text-sm font-medium text-slate-900 outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 dark:border-slate-700 dark:bg-slate-900 dark:text-white"
            >
              <option value="5">5 questions</option>
              <option value="10">10 questions</option>
              <option value="15">15 questions</option>
              <option value="20">20 questions</option>
              <option value="25">25 questions</option>
            </select>
          </div>}

          {/* Time limit */}

          {testType !== "full" && (
            <select
              id="timeLimit"
              value={timeLimit}
              onChange={(e) => setTimeLimit(e.target.value)}
              className="h-12 w-full rounded-xl border border-slate-200 bg-white px-4 text-sm font-medium text-slate-900 outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 dark:border-slate-700 dark:bg-slate-900 dark:text-white"
            >
              <option value="10">10 minutes</option>
              <option value="20">20 minutes</option>
              <option value="30">30 minutes</option>
              <option value="45">45 minutes</option>
              <option value="60">60 minutes</option>
            </select>
          )}

          {/* Summary */}

          {testType !== "full" && <div className="rounded-2xl border border-blue-100 bg-blue-50 p-5 dark:border-blue-500/20 dark:bg-blue-500/5">
            <p className="text-sm font-semibold text-blue-900 dark:text-blue-200">
              Your test
            </p>

            <div className="mt-3 grid gap-3 sm:grid-cols-3">
              <div>
                <p className="text-xs text-blue-700/70 dark:text-blue-300/70">
                  Type
                </p>

                <p className="mt-1 font-semibold text-blue-900 dark:text-blue-100">
                  {title}
                </p>
              </div>

              <div>
                <p className="text-xs text-blue-700/70 dark:text-blue-300/70">
                  Questions
                </p>

                <p className="mt-1 font-semibold text-blue-900 dark:text-blue-100">
                  {questionCount}
                </p>
              </div>

              <div>
                <p className="text-xs text-blue-700/70 dark:text-blue-300/70">
                  Time
                </p>

                <p className="mt-1 font-semibold text-blue-900 dark:text-blue-100">
                  {timeLimit} minutes
                </p>
              </div>
            </div>
          </div>}

          {/* Error */}

          {error && (
            <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700 dark:border-red-500/20 dark:bg-red-500/10 dark:text-red-300">
              {error}
            </div>
          )}

          {/* Start */}

          <button
            type="button"
            onClick={handleStartTest}
            disabled={
              (testType !== "full" && loadingSubjects) ||
              loadingTopics ||
              (testType === "topic" && (!subject || !topic))
            }
            className="flex h-13 w-full items-center justify-center rounded-2xl bg-blue-600 px-6 py-4 font-semibold text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50"
          >
            Start Test
          </button>
        </div>
      </div>
    </div>
  );
}
