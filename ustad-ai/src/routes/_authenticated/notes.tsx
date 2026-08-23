import { useEffect, useState } from "react";
import { useInfiniteQuery, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { Clock3, FileText, Link2, NotebookPen, Plus, Search } from "lucide-react";
import { formatDistanceToNow } from "date-fns";

import NoteEditor from "@/components/notes/NoteEditor";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  createNote,
  deleteNote,
  getNote,
  getNotes,
  updateNote,
  type Note,
  type NoteQuestionContext,
  type NoteSourceType,
} from "@/lib/api";

export const Route = createFileRoute("/_authenticated/notes")({
  validateSearch: (search: Record<string, unknown>) => ({
    new: search.new === "mcq" ? "mcq" : undefined,
    questionId:
      Number.isInteger(Number(search.questionId)) && Number(search.questionId) > 0
        ? Number(search.questionId)
        : undefined,
    subject: typeof search.subject === "string" ? search.subject : undefined,
    topic: typeof search.topic === "string" ? search.topic : undefined,
    question: typeof search.question === "string" ? search.question : undefined,
    correctAnswer: typeof search.correctAnswer === "string" ? search.correctAnswer : undefined,
  }),
  head: () => ({
    meta: [{ title: "Notes • Ustad AI" }],
  }),
  component: NotesPage,
});

const PAGE_SIZE = 24;
type VisibleSource = "all" | "manual" | "mcq" | "ai";

function sourceLabel(source: NoteSourceType) {
  if (source === "mcq") return "From MCQ";
  if (source === "ai") return "AI note";
  return "Manual";
}

function NotesPage() {
  const searchParams = Route.useSearch();
  const navigate = useNavigate({ from: Route.fullPath });
  const queryClient = useQueryClient();
  const [searchInput, setSearchInput] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [source, setSource] = useState<VisibleSource>("all");
  const [manualEditorOpen, setManualEditorOpen] = useState(false);
  const [selectedNoteId, setSelectedNoteId] = useState<number | null>(null);

  useEffect(() => {
    const timer = window.setTimeout(() => setDebouncedSearch(searchInput.trim()), 300);
    return () => window.clearTimeout(timer);
  }, [searchInput]);

  const notesQuery = useInfiniteQuery({
    queryKey: ["notes", { source, search: debouncedSearch }],
    initialPageParam: 0,
    queryFn: ({ pageParam }) =>
      getNotes({
        source_type: source === "all" ? undefined : source,
        search: debouncedSearch || undefined,
        limit: PAGE_SIZE,
        offset: pageParam,
      }),
    getNextPageParam: (lastPage, pages) =>
      lastPage.length === PAGE_SIZE ? pages.length * PAGE_SIZE : undefined,
  });

  const selectedNoteQuery = useQuery({
    queryKey: ["notes", "detail", selectedNoteId],
    queryFn: () => getNote(selectedNoteId as number),
    enabled: selectedNoteId !== null,
  });

  const linkedQuestion: NoteQuestionContext | null =
    searchParams.new === "mcq" &&
    searchParams.questionId &&
    searchParams.subject &&
    searchParams.topic &&
    searchParams.question &&
    searchParams.correctAnswer
      ? {
          id: searchParams.questionId,
          subject: searchParams.subject,
          topic: searchParams.topic,
          question: searchParams.question,
          correct_answer: searchParams.correctAnswer,
        }
      : null;

  function closeCreateEditor() {
    setManualEditorOpen(false);
    if (searchParams.new) {
      void navigate({
        search: {
          new: undefined,
          questionId: undefined,
          subject: undefined,
          topic: undefined,
          question: undefined,
          correctAnswer: undefined,
        },
        replace: true,
      });
    }
  }

  const createMutation = useMutation({
    mutationFn: (values: { title: string; content: string }) =>
      createNote(
        linkedQuestion
          ? {
              ...values,
              question_id: linkedQuestion.id,
              source_type: "mcq",
            }
          : {
              ...values,
              source_type: "manual",
            },
      ),
    onSuccess: async () => {
      setSource("all");
      setSearchInput("");
      setDebouncedSearch("");
      await queryClient.invalidateQueries({ queryKey: ["notes"] });
      closeCreateEditor();
    },
  });

  const updateMutation = useMutation({
    mutationFn: (values: { title: string; content: string }) =>
      updateNote(selectedNoteId as number, values),
    onSuccess: async (note) => {
      queryClient.setQueryData(["notes", "detail", note.id], note);
      await queryClient.invalidateQueries({ queryKey: ["notes"] });
      setSelectedNoteId(null);
    },
  });

  const deleteMutation = useMutation({
    mutationFn: () => deleteNote(selectedNoteId as number),
    onSuccess: async () => {
      setSelectedNoteId(null);
      await queryClient.invalidateQueries({ queryKey: ["notes"] });
    },
  });

  const notes = notesQuery.data?.pages.flat() ?? [];
  const isCreateOpen = manualEditorOpen || Boolean(linkedQuestion);
  const createTitle = linkedQuestion ? `${linkedQuestion.topic} note` : "";

  return (
    <main className="mx-auto w-full max-w-6xl space-y-7">
      <header className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-3">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-blue-100 text-blue-600 dark:bg-blue-500/10 dark:text-blue-300">
            <NotebookPen className="h-6 w-6" aria-hidden="true" />
          </div>
          <div>
            <h1 className="text-3xl font-extrabold text-slate-900 dark:text-white">Notes</h1>
            <p className="mt-1 text-slate-500 dark:text-slate-400">
              Keep your own study notes in one place.
            </p>
          </div>
        </div>
        <Button
          type="button"
          onClick={() => {
            createMutation.reset();
            setManualEditorOpen(true);
          }}
          className="h-11 bg-blue-600 px-5 hover:bg-blue-700"
        >
          <Plus aria-hidden="true" />
          New Note
        </Button>
      </header>

      <section className="space-y-4 rounded-2xl border border-slate-200 bg-white p-4 sm:p-5 dark:border-slate-800 dark:bg-slate-900">
        <div className="relative">
          <Search
            className="pointer-events-none absolute left-3 top-1/2 h-5 w-5 -translate-y-1/2 text-slate-400"
            aria-hidden="true"
          />
          <Input
            type="search"
            value={searchInput}
            onChange={(event) => setSearchInput(event.target.value)}
            placeholder="Search notes..."
            aria-label="Search notes"
            className="h-11 pl-10"
          />
        </div>

        <div className="flex flex-wrap gap-2" aria-label="Filter notes by source">
          {(
            [
              ["all", "All"],
              ["manual", "Manual"],
              ["mcq", "From MCQs"],
              ["ai", "AI"],
            ] as const
          ).map(([value, label]) => (
            <button
              key={value}
              type="button"
              aria-pressed={source === value}
              onClick={() => setSource(value)}
              className={`rounded-full px-4 py-2 text-sm font-semibold transition ${
                source === value
                  ? "bg-blue-600 text-white"
                  : "bg-slate-100 text-slate-600 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700"
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      </section>

      {notesQuery.isLoading ? (
        <div className="rounded-3xl border border-slate-200 bg-white p-10 text-center text-slate-500 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-400">
          Loading your notes...
        </div>
      ) : notesQuery.isError ? (
        <div className="rounded-3xl border border-red-200 bg-red-50 p-10 text-center dark:border-red-500/20 dark:bg-red-500/10">
          <p className="font-semibold text-red-700 dark:text-red-300">
            We could not load your notes.
          </p>
          <Button
            type="button"
            variant="outline"
            className="mt-4"
            onClick={() => void notesQuery.refetch()}
          >
            Try again
          </Button>
        </div>
      ) : notes.length === 0 ? (
        <div className="rounded-3xl border border-dashed border-slate-300 bg-white p-12 text-center dark:border-slate-700 dark:bg-slate-900">
          <FileText className="mx-auto h-12 w-12 text-slate-400" aria-hidden="true" />
          <h2 className="mt-4 text-xl font-bold text-slate-900 dark:text-white">
            {debouncedSearch || source !== "all" ? "No notes match your search" : "No notes yet"}
          </h2>
          <p className="mx-auto mt-2 max-w-md text-slate-500 dark:text-slate-400">
            {debouncedSearch || source !== "all"
              ? "Try a different search or filter."
              : "Create your first note to start building your study workspace."}
          </p>
        </div>
      ) : (
        <section className="grid gap-4 md:grid-cols-2">
          {notes.map((note: Note) => (
            <button
              key={note.id}
              type="button"
              onClick={() => {
                updateMutation.reset();
                deleteMutation.reset();
                setSelectedNoteId(note.id);
              }}
              className="group rounded-2xl border border-slate-200 bg-white p-5 text-left shadow-sm transition hover:-translate-y-0.5 hover:border-blue-300 hover:shadow-md dark:border-slate-800 dark:bg-slate-900 dark:hover:border-blue-500/50"
            >
              <div className="flex items-start justify-between gap-3">
                <h2 className="line-clamp-1 text-lg font-bold text-slate-900 group-hover:text-blue-600 dark:text-white dark:group-hover:text-blue-300">
                  {note.title}
                </h2>
                <span className="shrink-0 rounded-full bg-slate-100 px-2.5 py-1 text-xs font-semibold text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                  {sourceLabel(note.source_type)}
                </span>
              </div>
              <p className="mt-3 line-clamp-3 whitespace-pre-line text-sm leading-6 text-slate-600 dark:text-slate-300">
                {note.content}
              </p>
              {note.source_type !== "manual" && note.linked_question && (
                <div className="mt-4 flex items-start gap-2 rounded-xl bg-blue-50 px-3 py-2 text-sm text-blue-700 dark:bg-blue-500/10 dark:text-blue-300">
                  <Link2 className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
                  <span>
                    <span className="font-semibold">
                      {note.linked_question.subject} • {note.linked_question.topic}
                    </span>
                    <span className="block text-xs">Linked to MCQ</span>
                  </span>
                </div>
              )}
              <div className="mt-4 flex items-center gap-1.5 text-xs text-slate-400">
                <Clock3 className="h-3.5 w-3.5" aria-hidden="true" />
                Updated {formatDistanceToNow(new Date(note.updated_at), { addSuffix: true })}
              </div>
            </button>
          ))}
        </section>
      )}

      {notesQuery.hasNextPage && (
        <div className="flex justify-center">
          <Button
            type="button"
            variant="outline"
            disabled={notesQuery.isFetchingNextPage}
            onClick={() => void notesQuery.fetchNextPage()}
          >
            {notesQuery.isFetchingNextPage ? "Loading..." : "Load more"}
          </Button>
        </div>
      )}

      {selectedNoteId !== null && selectedNoteQuery.isLoading && (
        <p className="text-center text-sm text-slate-500">Loading note...</p>
      )}
      {selectedNoteId !== null && selectedNoteQuery.isError && (
        <div className="rounded-xl bg-red-50 p-4 text-sm text-red-700 dark:bg-red-500/10 dark:text-red-300">
          This note could not be loaded.{" "}
          <button
            type="button"
            className="font-semibold underline"
            onClick={() => setSelectedNoteId(null)}
          >
            Close
          </button>
        </div>
      )}

      <NoteEditor
        open={isCreateOpen}
        heading={linkedQuestion ? "Make a note from this MCQ" : "New note"}
        initialTitle={createTitle}
        initialContent=""
        linkedQuestion={linkedQuestion}
        isSaving={createMutation.isPending}
        error={createMutation.isError ? createMutation.error.message : null}
        onOpenChange={(open) => !open && closeCreateEditor()}
        onSave={(values) => createMutation.mutate(values)}
      />

      {selectedNoteQuery.data && (
        <NoteEditor
          open={selectedNoteId !== null}
          heading="Edit note"
          initialTitle={selectedNoteQuery.data.title}
          initialContent={selectedNoteQuery.data.content}
          linkedQuestion={selectedNoteQuery.data.linked_question}
          isSaving={updateMutation.isPending}
          isDeleting={deleteMutation.isPending}
          error={
            updateMutation.isError
              ? updateMutation.error.message
              : deleteMutation.isError
                ? deleteMutation.error.message
                : null
          }
          canDelete
          onOpenChange={(open) => !open && setSelectedNoteId(null)}
          onSave={(values) => updateMutation.mutate(values)}
          onDelete={() => deleteMutation.mutate()}
        />
      )}
    </main>
  );
}
