import { useQuery } from "@tanstack/react-query";
import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { Bookmark, BookOpen, NotebookPen, SlidersHorizontal } from "lucide-react";

import BookmarkButton from "@/components/exam/BookmarkButton";
import ContextualChatButton from "@/components/ai/ContextualChatButton";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { savedQuestionKeys, useBookmarkMutation } from "@/hooks/use-saved-questions";
import { getSavedQuestions, type SavedQuestion } from "@/lib/api";
import { SAVED_QUESTION_PROMPT } from "@/lib/contextual-chat";

export const Route = createFileRoute("/_authenticated/saved-mcqs")({
  validateSearch: (search: Record<string, unknown>) => ({
    subject: typeof search.subject === "string" ? search.subject : undefined,
    topic: typeof search.topic === "string" ? search.topic : undefined,
  }),
  head: () => ({
    meta: [{ title: "Saved MCQs • Ustad AI" }],
  }),
  component: SavedMcqsPage,
});

const optionLetters = ["A", "B", "C", "D"];

function getOptions(question: SavedQuestion) {
  return [question.option_a, question.option_b, question.option_c, question.option_d];
}

async function getAllSavedQuestions() {
  const pageSize = 100;
  const savedQuestions: SavedQuestion[] = [];
  let offset = 0;

  while (true) {
    const page = await getSavedQuestions({ limit: pageSize, offset });
    savedQuestions.push(...page);
    if (page.length < pageSize) return savedQuestions;
    offset += pageSize;
  }
}

function SavedMcqsPage() {
  const { subject, topic } = Route.useSearch();
  const navigate = useNavigate({ from: Route.fullPath });
  const savedQuestionsQuery = useQuery({
    queryKey: [...savedQuestionKeys.all, "page"],
    queryFn: getAllSavedQuestions,
  });
  const removeMutation = useBookmarkMutation();

  const allQuestions = savedQuestionsQuery.data ?? [];
  const subjects = [...new Set(allQuestions.map((item) => item.subject))].sort();
  const topics = [
    ...new Set(
      allQuestions.filter((item) => !subject || item.subject === subject).map((item) => item.topic),
    ),
  ].sort();
  const visibleQuestions = allQuestions.filter(
    (item) => (!subject || item.subject === subject) && (!topic || item.topic === topic),
  );

  function setFilters(nextSubject?: string, nextTopic?: string) {
    void navigate({
      search: {
        subject: nextSubject,
        topic: nextTopic,
      },
      replace: true,
    });
  }

  return (
    <main className="mx-auto w-full max-w-6xl space-y-8">
      <header>
        <div className="flex items-center gap-3">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-blue-100 text-blue-600 dark:bg-blue-500/10 dark:text-blue-300">
            <Bookmark className="h-6 w-6" aria-hidden="true" />
          </div>
          <div>
            <h1 className="text-3xl font-extrabold text-slate-900 dark:text-white">Saved MCQs</h1>
            <p className="mt-1 text-slate-500 dark:text-slate-400">
              Review the questions you bookmarked from your test results.
            </p>
          </div>
        </div>
      </header>

      {!savedQuestionsQuery.isLoading && allQuestions.length > 0 && (
        <section className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
          <div className="mb-4 flex items-center gap-2 font-semibold text-slate-700 dark:text-slate-200">
            <SlidersHorizontal className="h-5 w-5" aria-hidden="true" />
            Filter saved questions
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-2 block text-sm font-medium text-slate-600 dark:text-slate-300">
                Subject
              </label>
              <Select
                value={subject ?? "all"}
                onValueChange={(value) =>
                  setFilters(value === "all" ? undefined : value, undefined)
                }
              >
                <SelectTrigger>
                  <SelectValue placeholder="All subjects" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All subjects</SelectItem>
                  {subjects.map((value) => (
                    <SelectItem key={value} value={value}>
                      {value}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div>
              <label className="mb-2 block text-sm font-medium text-slate-600 dark:text-slate-300">
                Topic
              </label>
              <Select
                value={topic ?? "all"}
                onValueChange={(value) => setFilters(subject, value === "all" ? undefined : value)}
              >
                <SelectTrigger>
                  <SelectValue placeholder="All topics" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All topics</SelectItem>
                  {topics.map((value) => (
                    <SelectItem key={value} value={value}>
                      {value}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>
        </section>
      )}

      {savedQuestionsQuery.isLoading ? (
        <div className="rounded-3xl border border-slate-200 bg-white p-10 text-center text-slate-500 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-400">
          Loading your saved questions...
        </div>
      ) : savedQuestionsQuery.isError ? (
        <div className="rounded-3xl border border-red-200 bg-red-50 p-10 text-center text-red-700 dark:border-red-500/20 dark:bg-red-500/10 dark:text-red-300">
          We could not load your saved questions. Please try again.
        </div>
      ) : allQuestions.length === 0 ? (
        <div className="rounded-3xl border border-dashed border-slate-300 bg-white p-12 text-center dark:border-slate-700 dark:bg-slate-900">
          <BookOpen className="mx-auto h-12 w-12 text-slate-400" aria-hidden="true" />
          <h2 className="mt-4 text-xl font-bold text-slate-900 dark:text-white">
            No saved MCQs yet
          </h2>
          <p className="mx-auto mt-2 max-w-md text-slate-500 dark:text-slate-400">
            Bookmark useful questions from a test Results page and they will appear here.
          </p>
        </div>
      ) : visibleQuestions.length === 0 ? (
        <div className="rounded-3xl border border-slate-200 bg-white p-10 text-center text-slate-500 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-400">
          No saved questions match these filters.
        </div>
      ) : (
        <section className="space-y-6">
          {visibleQuestions.map((item) => {
            const options = getOptions(item);
            return (
              <article
                key={item.id}
                className="rounded-3xl border border-slate-200 bg-white p-7 shadow-sm dark:border-slate-800 dark:bg-slate-900"
              >
                <div className="flex items-start justify-between gap-4">
                  <div className="flex flex-wrap gap-2">
                    <span className="rounded-full bg-blue-50 px-3 py-1 text-sm font-semibold text-blue-600 dark:bg-blue-500/10 dark:text-blue-300">
                      {item.subject}
                    </span>
                    <span className="rounded-full bg-slate-100 px-3 py-1 text-sm font-medium text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                      {item.topic}
                    </span>
                  </div>
                  <div className="flex shrink-0 flex-wrap justify-end gap-2">
                    <ContextualChatButton
                      label="Ask Ustad about this"
                      prompt={SAVED_QUESTION_PROMPT}
                      context={{ type: "saved_question", question_id: item.question_id }}
                    />
                    <Link
                      to="/notes"
                      search={{
                        new: "mcq",
                        questionId: item.question_id,
                        subject: item.subject,
                        topic: item.topic,
                        question: item.question,
                        correctAnswer: options[item.correct_option],
                      }}
                      aria-label={`Make a note for ${item.question}`}
                      className="inline-flex h-9 items-center gap-2 rounded-xl border border-slate-200 px-3 text-sm font-semibold text-slate-600 transition hover:bg-slate-50 hover:text-blue-600 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800 dark:hover:text-blue-300"
                    >
                      <NotebookPen className="h-4 w-4" aria-hidden="true" />
                      Make Note
                    </Link>
                    <BookmarkButton
                      isSaved
                      showText
                      isLoading={
                        removeMutation.isPending &&
                        removeMutation.variables?.questionId === item.question_id
                      }
                      disabled={removeMutation.isPending}
                      onToggle={() =>
                        removeMutation.mutate({
                          questionId: item.question_id,
                          shouldSave: false,
                        })
                      }
                    />
                  </div>
                </div>

                <h2 className="mt-5 text-xl font-bold leading-8 text-slate-900 dark:text-white">
                  {item.question}
                </h2>

                <div className="mt-6 grid gap-3 sm:grid-cols-2">
                  {options.map((option, index) => {
                    const isCorrect = index === item.correct_option;
                    return (
                      <div
                        key={`${item.question_id}-${index}`}
                        className={`rounded-xl border p-4 ${
                          isCorrect
                            ? "border-green-200 bg-green-50 text-green-900 dark:border-green-500/20 dark:bg-green-500/10 dark:text-green-200"
                            : "border-slate-200 bg-slate-50 text-slate-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300"
                        }`}
                      >
                        <span className="mr-2 font-bold">{optionLetters[index]}.</span>
                        {option}
                        {isCorrect && (
                          <span className="ml-2 text-xs font-bold uppercase">Correct</span>
                        )}
                      </div>
                    );
                  })}
                </div>

                {item.explanation && (
                  <div className="mt-5 rounded-2xl bg-blue-50 p-5 text-blue-900 dark:bg-blue-500/10 dark:text-blue-100">
                    <p className="text-sm font-bold">Explanation</p>
                    <p className="mt-2 leading-7 opacity-80">{item.explanation}</p>
                  </div>
                )}
              </article>
            );
          })}
        </section>
      )}
    </main>
  );
}
