import { useEffect, useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createFileRoute, Link } from "@tanstack/react-router";
import { addDays, format, parseISO } from "date-fns";
import { CalendarDays, Check, Clock3, Pencil, Plus, Trash2 } from "lucide-react";

import StudyBlockDialog from "@/components/study-plan/StudyBlockDialog";
import StudyPlanDialog from "@/components/study-plan/StudyPlanDialog";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";
import {
  createStudyBlock,
  createStudyPlan,
  deleteStudyBlock,
  deleteStudyPlan,
  getStudyPlanBlocks,
  getStudyPlans,
  getSubjects,
  updateStudyBlock,
  updateStudyPlan,
  type StudyBlock,
  type StudyBlockInput,
  type StudyPlan,
  type StudyPlanInput,
} from "@/lib/api";

export const Route = createFileRoute("/_authenticated/study-plan")({
  head: () => ({ meta: [{ title: "Study Plan • Ustad AI" }] }),
  component: StudyPlanPage,
});

const planKeys = { all: ["study-plans"] as const };
const blockKey = (planId: number | null) => ["study-blocks", planId] as const;

function localDate(date: Date) {
  return format(date, "yyyy-MM-dd");
}

function displayDate(value: string) {
  return format(parseISO(value), "MMM d, yyyy");
}

interface BlockGroups {
  overdue: StudyBlock[];
  today: StudyBlock[];
  tomorrow: StudyBlock[];
  upcoming: StudyBlock[];
  completedPast: StudyBlock[];
}

function groupStudyBlocks(blocks: StudyBlock[], today: string, tomorrow: string): BlockGroups {
  const groups: BlockGroups = {
    overdue: [],
    today: [],
    tomorrow: [],
    upcoming: [],
    completedPast: [],
  };
  for (const block of blocks) {
    if (block.date < today) {
      (block.completed ? groups.completedPast : groups.overdue).push(block);
    } else if (block.date === today) {
      groups.today.push(block);
    } else if (block.date === tomorrow) {
      groups.tomorrow.push(block);
    } else {
      groups.upcoming.push(block);
    }
  }
  return groups;
}

function StudyPlanPage() {
  const queryClient = useQueryClient();
  const [selectedPlanId, setSelectedPlanId] = useState<number | null>(null);
  const [planDialogMode, setPlanDialogMode] = useState<"create" | "edit" | null>(null);
  const [blockDialogMode, setBlockDialogMode] = useState<"create" | "edit" | null>(null);
  const [editingBlock, setEditingBlock] = useState<StudyBlock | null>(null);
  const [confirmPlanDelete, setConfirmPlanDelete] = useState(false);
  const [deletingBlock, setDeletingBlock] = useState<StudyBlock | null>(null);

  const plansQuery = useQuery({ queryKey: planKeys.all, queryFn: getStudyPlans });
  const subjectsQuery = useQuery({
    queryKey: ["subjects"],
    queryFn: getSubjects,
    staleTime: 5 * 60_000,
  });
  const plans = useMemo(() => plansQuery.data ?? [], [plansQuery.data]);

  useEffect(() => {
    if (plans.length === 0) {
      setSelectedPlanId(null);
    } else if (!selectedPlanId || !plans.some((plan) => plan.id === selectedPlanId)) {
      setSelectedPlanId(plans[0].id);
    }
  }, [plans, selectedPlanId]);

  const selectedPlan = plans.find((plan) => plan.id === selectedPlanId) ?? null;
  const blocksQuery = useQuery({
    queryKey: blockKey(selectedPlanId),
    queryFn: () => getStudyPlanBlocks(selectedPlanId as number),
    enabled: selectedPlanId !== null,
  });

  const createPlanMutation = useMutation({
    mutationFn: createStudyPlan,
    onSuccess: async (plan) => {
      await queryClient.invalidateQueries({ queryKey: planKeys.all });
      setSelectedPlanId(plan.id);
      setPlanDialogMode(null);
    },
  });
  const updatePlanMutation = useMutation({
    mutationFn: (input: StudyPlanInput) => updateStudyPlan(selectedPlanId as number, input),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: planKeys.all });
      setPlanDialogMode(null);
    },
  });
  const deletePlanMutation = useMutation({
    mutationFn: () => deleteStudyPlan(selectedPlanId as number),
    onSuccess: async () => {
      setConfirmPlanDelete(false);
      setSelectedPlanId(null);
      await queryClient.invalidateQueries({ queryKey: planKeys.all });
    },
  });

  const createBlockMutation = useMutation({
    mutationFn: (input: StudyBlockInput) => createStudyBlock(selectedPlanId as number, input),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: blockKey(selectedPlanId) });
      setBlockDialogMode(null);
    },
  });
  const updateBlockMutation = useMutation({
    mutationFn: (input: StudyBlockInput) => updateStudyBlock(editingBlock?.id as number, input),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: blockKey(selectedPlanId) });
      setBlockDialogMode(null);
      setEditingBlock(null);
    },
  });
  const deleteBlockMutation = useMutation({
    mutationFn: () => deleteStudyBlock(deletingBlock?.id as number),
    onSuccess: async () => {
      setDeletingBlock(null);
      await queryClient.invalidateQueries({ queryKey: blockKey(selectedPlanId) });
    },
  });
  const completionMutation = useMutation({
    mutationFn: ({ blockId, completed }: { blockId: number; completed: boolean }) =>
      updateStudyBlock(blockId, { completed }),
    onMutate: async ({ blockId, completed }) => {
      const key = blockKey(selectedPlanId);
      await queryClient.cancelQueries({ queryKey: key });
      const previous = queryClient.getQueryData<StudyBlock[]>(key);
      queryClient.setQueryData<StudyBlock[]>(key, (current = []) =>
        current.map((block) => (block.id === blockId ? { ...block, completed } : block)),
      );
      return { previous, key };
    },
    onError: (_error, _variables, context) => {
      if (context?.previous) queryClient.setQueryData(context.key, context.previous);
    },
    onSettled: () => queryClient.invalidateQueries({ queryKey: blockKey(selectedPlanId) }),
  });

  const today = localDate(new Date());
  const tomorrow = localDate(addDays(new Date(), 1));
  const groups = useMemo(
    () => groupStudyBlocks(blocksQuery.data ?? [], today, tomorrow),
    [blocksQuery.data, today, tomorrow],
  );
  const planInitialValues = useMemo<StudyPlanInput | undefined>(
    () =>
      selectedPlan
        ? {
            title: selectedPlan.title,
            start_date: selectedPlan.start_date,
            end_date: selectedPlan.end_date,
          }
        : undefined,
    [selectedPlan],
  );
  const blockInitialValues = useMemo<StudyBlockInput>(
    () =>
      editingBlock
        ? {
            date: editingBlock.date,
            subject: editingBlock.subject,
            topic: editingBlock.topic,
            title: editingBlock.title,
            duration_minutes: editingBlock.duration_minutes,
            block_type: editingBlock.block_type,
            test_mode: editingBlock.test_mode,
            question_count: editingBlock.question_count,
          }
        : {
            date: today,
            subject: "",
            topic: null,
            title: "",
            duration_minutes: 45,
            block_type: "study",
            test_mode: null,
            question_count: null,
          },
    [editingBlock, today],
  );

  if (plansQuery.isLoading) return <StatusCard>Loading your study plans...</StatusCard>;
  if (plansQuery.isError)
    return <StatusCard error>We could not load your study plans. Please try again.</StatusCard>;

  if (plans.length === 0) {
    return (
      <main className="mx-auto w-full max-w-5xl">
        <div className="rounded-3xl border border-dashed border-slate-300 bg-white px-6 py-16 text-center dark:border-slate-700 dark:bg-slate-900">
          <CalendarDays className="mx-auto h-14 w-14 text-blue-500" aria-hidden="true" />
          <h1 className="mt-5 text-3xl font-extrabold text-slate-900 dark:text-white">
            Study Plan
          </h1>
          <p className="mt-3 text-slate-500 dark:text-slate-400">
            Create a plan to organise your preparation.
          </p>
          <Button
            className="mt-7 bg-blue-600 hover:bg-blue-700"
            onClick={() => {
              createPlanMutation.reset();
              setPlanDialogMode("create");
            }}
          >
            <Plus aria-hidden="true" /> Create Study Plan
          </Button>
        </div>
        <StudyPlanDialog
          open={planDialogMode === "create"}
          heading="Create study plan"
          isSaving={createPlanMutation.isPending}
          error={createPlanMutation.isError ? createPlanMutation.error.message : null}
          onOpenChange={(open) => !open && setPlanDialogMode(null)}
          onSave={(values) => createPlanMutation.mutate(values)}
        />
      </main>
    );
  }

  if (!selectedPlan) return <StatusCard>Loading your study plan...</StatusCard>;

  return (
    <main className="mx-auto w-full max-w-6xl space-y-7">
      <header className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <p className="text-sm font-semibold uppercase tracking-wider text-blue-600 dark:text-blue-300">
            My Study Plan
          </p>
          <h1 className="mt-1 text-3xl font-extrabold text-slate-900 dark:text-white">
            {selectedPlan.title}
          </h1>
          <p className="mt-2 text-slate-500 dark:text-slate-400">
            {displayDate(selectedPlan.start_date)} – {displayDate(selectedPlan.end_date)}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button
            variant="outline"
            onClick={() => {
              updatePlanMutation.reset();
              setPlanDialogMode("edit");
            }}
          >
            <Pencil aria-hidden="true" /> Edit Plan
          </Button>
          <Button
            className="bg-blue-600 hover:bg-blue-700"
            onClick={() => {
              createBlockMutation.reset();
              setBlockDialogMode("create");
            }}
          >
            <Plus aria-hidden="true" /> Add Study Block
          </Button>
        </div>
      </header>

      <section className="flex flex-col gap-3 rounded-2xl border border-slate-200 bg-white p-4 sm:flex-row sm:items-center sm:justify-between dark:border-slate-800 dark:bg-slate-900">
        <div className="flex items-center gap-3">
          <label
            htmlFor="plan-selector"
            className="text-sm font-semibold text-slate-600 dark:text-slate-300"
          >
            Plan
          </label>
          <select
            id="plan-selector"
            value={selectedPlan.id}
            onChange={(event) => setSelectedPlanId(Number(event.target.value))}
            className="h-10 min-w-48 rounded-xl border border-slate-200 bg-white px-3 text-sm font-medium text-slate-900 dark:border-slate-700 dark:bg-slate-900 dark:text-white"
          >
            {plans.map((plan) => (
              <option key={plan.id} value={plan.id}>
                {plan.title}
              </option>
            ))}
          </select>
        </div>
        <div className="flex gap-2">
          <Button
            variant="ghost"
            onClick={() => {
              createPlanMutation.reset();
              setPlanDialogMode("create");
            }}
          >
            <Plus aria-hidden="true" /> New plan
          </Button>
          <Button
            variant="ghost"
            className="text-red-600 hover:bg-red-50 hover:text-red-700 dark:text-red-400 dark:hover:bg-red-500/10"
            onClick={() => setConfirmPlanDelete(true)}
          >
            <Trash2 aria-hidden="true" /> Delete plan
          </Button>
        </div>
      </section>

      {blocksQuery.isLoading ? (
        <StatusCard>Loading study blocks...</StatusCard>
      ) : blocksQuery.isError ? (
        <StatusCard error>We could not load this plan's study blocks.</StatusCard>
      ) : (blocksQuery.data ?? []).length === 0 ? (
        <div className="rounded-3xl border border-dashed border-slate-300 bg-white p-12 text-center dark:border-slate-700 dark:bg-slate-900">
          <Clock3 className="mx-auto h-11 w-11 text-slate-400" aria-hidden="true" />
          <h2 className="mt-4 text-xl font-bold text-slate-900 dark:text-white">
            No study blocks yet
          </h2>
          <p className="mt-2 text-slate-500 dark:text-slate-400">
            Add your first focused study session to this plan.
          </p>
        </div>
      ) : (
        <div className="space-y-8">
          <BlockSection
            title="Overdue"
            blocks={groups.overdue}
            tone="overdue"
            onToggle={(block) =>
              completionMutation.mutate({ blockId: block.id, completed: !block.completed })
            }
            onEdit={(block) => {
              updateBlockMutation.reset();
              setEditingBlock(block);
              setBlockDialogMode("edit");
            }}
            onDelete={setDeletingBlock}
          />
          <BlockSection
            title="Today"
            blocks={groups.today}
            onToggle={(block) =>
              completionMutation.mutate({ blockId: block.id, completed: !block.completed })
            }
            onEdit={(block) => {
              updateBlockMutation.reset();
              setEditingBlock(block);
              setBlockDialogMode("edit");
            }}
            onDelete={setDeletingBlock}
          />
          <BlockSection
            title="Tomorrow"
            blocks={groups.tomorrow}
            onToggle={(block) =>
              completionMutation.mutate({ blockId: block.id, completed: !block.completed })
            }
            onEdit={(block) => {
              updateBlockMutation.reset();
              setEditingBlock(block);
              setBlockDialogMode("edit");
            }}
            onDelete={setDeletingBlock}
          />
          <BlockSection
            title="Upcoming"
            blocks={groups.upcoming}
            showDate
            onToggle={(block) =>
              completionMutation.mutate({ blockId: block.id, completed: !block.completed })
            }
            onEdit={(block) => {
              updateBlockMutation.reset();
              setEditingBlock(block);
              setBlockDialogMode("edit");
            }}
            onDelete={setDeletingBlock}
          />
          <BlockSection
            title="Completed"
            blocks={groups.completedPast}
            showDate
            onToggle={(block) =>
              completionMutation.mutate({ blockId: block.id, completed: !block.completed })
            }
            onEdit={(block) => {
              updateBlockMutation.reset();
              setEditingBlock(block);
              setBlockDialogMode("edit");
            }}
            onDelete={setDeletingBlock}
          />
        </div>
      )}

      {completionMutation.isError && (
        <p role="alert" className="text-sm font-medium text-red-600 dark:text-red-400">
          The completion update could not be saved. Your previous state was restored.
        </p>
      )}

      <StudyPlanDialog
        open={planDialogMode !== null}
        heading={planDialogMode === "edit" ? "Edit study plan" : "Create study plan"}
        initialValues={planDialogMode === "edit" ? planInitialValues : undefined}
        isSaving={createPlanMutation.isPending || updatePlanMutation.isPending}
        error={
          planDialogMode === "edit" && updatePlanMutation.isError
            ? updatePlanMutation.error.message
            : planDialogMode === "create" && createPlanMutation.isError
              ? createPlanMutation.error.message
              : null
        }
        onOpenChange={(open) => !open && setPlanDialogMode(null)}
        onSave={(values) =>
          planDialogMode === "edit"
            ? updatePlanMutation.mutate(values)
            : createPlanMutation.mutate(values)
        }
      />
      <StudyBlockDialog
        open={blockDialogMode !== null}
        heading={blockDialogMode === "edit" ? "Edit study block" : "Add study block"}
        subjects={subjectsQuery.data ?? []}
        planStart={selectedPlan.start_date}
        planEnd={selectedPlan.end_date}
        initialValues={blockInitialValues}
        isSaving={createBlockMutation.isPending || updateBlockMutation.isPending}
        error={
          blockDialogMode === "edit" && updateBlockMutation.isError
            ? updateBlockMutation.error.message
            : blockDialogMode === "create" && createBlockMutation.isError
              ? createBlockMutation.error.message
              : null
        }
        onOpenChange={(open) => {
          if (!open) {
            setBlockDialogMode(null);
            setEditingBlock(null);
          }
        }}
        onSave={(values) =>
          blockDialogMode === "edit"
            ? updateBlockMutation.mutate(values)
            : createBlockMutation.mutate(values)
        }
      />

      <AlertDialog
        open={confirmPlanDelete}
        onOpenChange={(open) => !deletePlanMutation.isPending && setConfirmPlanDelete(open)}
      >
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete “{selectedPlan.title}”?</AlertDialogTitle>
            <AlertDialogDescription>
              This permanently deletes the plan and all of its study blocks.
            </AlertDialogDescription>
          </AlertDialogHeader>
          {deletePlanMutation.isError && (
            <p className="text-sm text-red-600">{deletePlanMutation.error.message}</p>
          )}
          <AlertDialogFooter>
            <AlertDialogCancel disabled={deletePlanMutation.isPending}>Cancel</AlertDialogCancel>
            <AlertDialogAction
              disabled={deletePlanMutation.isPending}
              onClick={(event) => {
                event.preventDefault();
                deletePlanMutation.mutate();
              }}
              className="bg-red-600 text-white hover:bg-red-700"
            >
              {deletePlanMutation.isPending ? "Deleting..." : "Delete plan"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
      <AlertDialog
        open={deletingBlock !== null}
        onOpenChange={(open) => !deleteBlockMutation.isPending && !open && setDeletingBlock(null)}
      >
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete this study block?</AlertDialogTitle>
            <AlertDialogDescription>
              “{deletingBlock?.title}” will be permanently removed.
            </AlertDialogDescription>
          </AlertDialogHeader>
          {deleteBlockMutation.isError && (
            <p className="text-sm text-red-600">{deleteBlockMutation.error.message}</p>
          )}
          <AlertDialogFooter>
            <AlertDialogCancel disabled={deleteBlockMutation.isPending}>Cancel</AlertDialogCancel>
            <AlertDialogAction
              disabled={deleteBlockMutation.isPending}
              onClick={(event) => {
                event.preventDefault();
                deleteBlockMutation.mutate();
              }}
              className="bg-red-600 text-white hover:bg-red-700"
            >
              {deleteBlockMutation.isPending ? "Deleting..." : "Delete block"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </main>
  );
}

function StatusCard({ children, error = false }: { children: React.ReactNode; error?: boolean }) {
  return (
    <div
      className={`mx-auto w-full max-w-5xl rounded-3xl border p-10 text-center ${error ? "border-red-200 bg-red-50 text-red-700 dark:border-red-500/20 dark:bg-red-500/10 dark:text-red-300" : "border-slate-200 bg-white text-slate-500 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-400"}`}
    >
      {children}
    </div>
  );
}

function BlockSection({
  title,
  blocks,
  showDate = false,
  tone,
  onToggle,
  onEdit,
  onDelete,
}: {
  title: string;
  blocks: StudyBlock[];
  showDate?: boolean;
  tone?: "overdue";
  onToggle: (block: StudyBlock) => void;
  onEdit: (block: StudyBlock) => void;
  onDelete: (block: StudyBlock) => void;
}) {
  if (blocks.length === 0) return null;
  return (
    <section>
      <h2
        className={`mb-3 text-xs font-extrabold uppercase tracking-[0.2em] ${tone === "overdue" ? "text-amber-600 dark:text-amber-400" : "text-slate-500 dark:text-slate-400"}`}
      >
        {title}
      </h2>
      <div className="space-y-3">
        {blocks.map((block) => (
          <article
            key={block.id}
            className={`flex items-start gap-4 rounded-2xl border bg-white p-4 shadow-sm dark:bg-slate-900 ${block.completed ? "border-green-200 opacity-70 dark:border-green-500/20" : tone === "overdue" ? "border-amber-200 dark:border-amber-500/20" : "border-slate-200 dark:border-slate-800"}`}
          >
            <button
              type="button"
              aria-label={
                block.completed ? `Mark ${block.title} incomplete` : `Mark ${block.title} complete`
              }
              aria-pressed={block.completed}
              onClick={() => onToggle(block)}
              className={`mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-md border transition ${block.completed ? "border-green-600 bg-green-600 text-white" : "border-slate-300 hover:border-blue-500 dark:border-slate-600"}`}
            >
              {block.completed && <Check className="h-4 w-4" aria-hidden="true" />}
            </button>
            <div className="min-w-0 flex-1">
              <h3
                className={`font-bold text-slate-900 dark:text-white ${block.completed ? "line-through" : ""}`}
              >
                {block.title}
              </h3>
              <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
                {block.subject}
                {block.topic ? ` • ${block.topic}` : ""}
              </p>
              <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-400">
                {block.block_type === "mcq_test" ? (
                  <span>
                    {block.test_mode === "topic" ? "Topic Test" : "Subject Test"} •{" "}
                    {block.question_count} questions • {block.duration_minutes} min
                  </span>
                ) : (
                  <span>{block.duration_minutes} min</span>
                )}
                {showDate && <span>{displayDate(block.date)}</span>}
              </div>
              {block.block_type === "mcq_test" && block.test_mode && block.question_count && (
                <Link
                  to="/mock-tests/$id"
                  params={{ id: block.subject }}
                  search={{
                    count: block.question_count,
                    timeLimit: block.duration_minutes,
                    topic: block.test_mode === "topic" ? (block.topic ?? undefined) : undefined,
                  }}
                  className="mt-3 inline-flex items-center rounded-xl bg-blue-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-blue-700"
                >
                  Start Test
                </Link>
              )}
            </div>
            <div className="flex shrink-0 gap-1">
              <Button
                type="button"
                size="icon"
                variant="ghost"
                aria-label={`Edit ${block.title}`}
                onClick={() => onEdit(block)}
              >
                <Pencil aria-hidden="true" />
              </Button>
              <Button
                type="button"
                size="icon"
                variant="ghost"
                aria-label={`Delete ${block.title}`}
                onClick={() => onDelete(block)}
                className="text-red-500 hover:bg-red-50 hover:text-red-600 dark:hover:bg-red-500/10"
              >
                <Trash2 aria-hidden="true" />
              </Button>
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}
