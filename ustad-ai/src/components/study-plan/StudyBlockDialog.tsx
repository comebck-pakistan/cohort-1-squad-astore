import { useEffect, useState, type FormEvent } from "react";
import { useQuery } from "@tanstack/react-query";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { getTopics, type StudyBlockInput } from "@/lib/api";

interface StudyBlockDialogProps {
  open: boolean;
  heading: string;
  subjects: string[];
  planStart: string;
  planEnd: string;
  initialValues?: StudyBlockInput;
  isSaving: boolean;
  error?: string | null;
  onOpenChange: (open: boolean) => void;
  onSave: (values: StudyBlockInput) => void;
}

const emptyValues: StudyBlockInput = {
  date: "",
  subject: "",
  topic: null,
  title: "",
  duration_minutes: 45,
  block_type: "study",
  test_mode: null,
  question_count: null,
};

export default function StudyBlockDialog({
  open,
  heading,
  subjects,
  planStart,
  planEnd,
  initialValues = emptyValues,
  isSaving,
  error,
  onOpenChange,
  onSave,
}: StudyBlockDialogProps) {
  const [values, setValues] = useState(initialValues);
  const [duration, setDuration] = useState(String(initialValues.duration_minutes));
  const [questionCount, setQuestionCount] = useState(
    initialValues.question_count ? String(initialValues.question_count) : "30",
  );
  const [validationError, setValidationError] = useState<string | null>(null);
  const topicsQuery = useQuery({
    queryKey: ["topics", values.subject],
    queryFn: () => getTopics(values.subject),
    enabled: open && Boolean(values.subject.trim()),
    staleTime: 5 * 60_000,
  });

  useEffect(() => {
    if (!open) return;
    setValues(initialValues);
    setDuration(String(initialValues.duration_minutes));
    setQuestionCount(initialValues.question_count ? String(initialValues.question_count) : "30");
    setValidationError(null);
  }, [initialValues, open]);

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const minutes = Number(duration);
    const subject = values.subject.trim();
    const title = values.title.trim();
    const topic = values.topic?.trim() || null;
    const blockType = values.block_type ?? "study";
    const testMode = blockType === "mcq_test" ? values.test_mode : null;
    const questions = blockType === "mcq_test" ? Number(questionCount) : null;
    if (!values.date || !subject || !title) {
      setValidationError("Add a valid date, subject, and title.");
      return;
    }
    if (!Number.isInteger(minutes) || minutes <= 0) {
      setValidationError("Duration must be a positive whole number of minutes.");
      return;
    }
    if (blockType === "mcq_test" && !testMode) {
      setValidationError("Select a test mode.");
      return;
    }
    if (
      blockType === "mcq_test" &&
      (questions === null || !Number.isInteger(questions) || questions <= 0)
    ) {
      setValidationError("Number of questions must be a positive whole number.");
      return;
    }
    if (blockType === "mcq_test" && testMode === "topic" && !topic) {
      setValidationError("Select a topic for a topic test.");
      return;
    }
    setValidationError(null);
    onSave({
      date: values.date,
      subject,
      topic: blockType === "mcq_test" && testMode === "subject" ? null : topic,
      title,
      duration_minutes: minutes,
      block_type: blockType,
      test_mode: testMode,
      question_count: questions,
    });
  }

  const outsidePlan = Boolean(values.date && (values.date < planStart || values.date > planEnd));

  return (
    <Dialog open={open} onOpenChange={(next) => !isSaving && onOpenChange(next)}>
      <DialogContent className="max-h-[90vh] overflow-y-auto border-slate-200 bg-white sm:max-w-xl dark:border-slate-800 dark:bg-slate-900">
        <DialogHeader>
          <DialogTitle className="text-2xl text-slate-900 dark:text-white">{heading}</DialogTitle>
          <DialogDescription>Schedule one focused study session.</DialogDescription>
        </DialogHeader>
        <form className="space-y-4" onSubmit={submit}>
          <div>
            <span className="mb-2 block text-sm font-semibold text-slate-700 dark:text-slate-200">
              Block type
            </span>
            <div className="grid grid-cols-2 gap-2 rounded-xl bg-slate-100 p-1 dark:bg-slate-800">
              <Button
                type="button"
                variant={(values.block_type ?? "study") === "study" ? "default" : "ghost"}
                disabled={isSaving}
                onClick={() =>
                  setValues((current) => ({
                    ...current,
                    block_type: "study",
                    test_mode: null,
                    question_count: null,
                  }))
                }
              >
                Study / Revision
              </Button>
              <Button
                type="button"
                variant={values.block_type === "mcq_test" ? "default" : "ghost"}
                disabled={isSaving}
                onClick={() =>
                  setValues((current) => ({
                    ...current,
                    block_type: "mcq_test",
                    test_mode: current.test_mode ?? "subject",
                  }))
                }
              >
                MCQ Test
              </Button>
            </div>
          </div>
          <div>
            <label
              htmlFor="block-date"
              className="mb-2 block text-sm font-semibold text-slate-700 dark:text-slate-200"
            >
              Date
            </label>
            <Input
              id="block-date"
              type="date"
              value={values.date}
              disabled={isSaving}
              onChange={(event) =>
                setValues((current) => ({ ...current, date: event.target.value }))
              }
            />
            {outsidePlan && (
              <p className="mt-2 text-xs text-amber-600 dark:text-amber-400">
                This date is outside the plan period. You can still save it.
              </p>
            )}
          </div>
          {values.block_type === "mcq_test" && (
            <div>
              <span className="mb-2 block text-sm font-semibold text-slate-700 dark:text-slate-200">
                Test mode
              </span>
              <div className="grid grid-cols-2 gap-2">
                <Button
                  type="button"
                  variant={values.test_mode === "subject" ? "default" : "outline"}
                  disabled={isSaving}
                  onClick={() =>
                    setValues((current) => ({ ...current, test_mode: "subject", topic: null }))
                  }
                >
                  Subject Test
                </Button>
                <Button
                  type="button"
                  variant={values.test_mode === "topic" ? "default" : "outline"}
                  disabled={isSaving}
                  onClick={() => setValues((current) => ({ ...current, test_mode: "topic" }))}
                >
                  Topic Test
                </Button>
              </div>
            </div>
          )}
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label
                htmlFor="block-subject"
                className="mb-2 block text-sm font-semibold text-slate-700 dark:text-slate-200"
              >
                Subject
              </label>
              <Input
                id="block-subject"
                list="study-subjects"
                value={values.subject}
                disabled={isSaving}
                onChange={(event) =>
                  setValues((current) => ({ ...current, subject: event.target.value, topic: null }))
                }
                placeholder="Physics"
              />
              <datalist id="study-subjects">
                {subjects.map((subject) => (
                  <option key={subject} value={subject} />
                ))}
              </datalist>
            </div>
            {((values.block_type ?? "study") === "study" || values.test_mode === "topic") && (
              <div>
                <label
                  htmlFor="block-topic"
                  className="mb-2 block text-sm font-semibold text-slate-700 dark:text-slate-200"
                >
                  Topic{" "}
                  {(values.block_type ?? "study") === "study" && (
                    <span className="font-normal text-slate-400">(optional)</span>
                  )}
                </label>
                <Input
                  id="block-topic"
                  list="study-topics"
                  value={values.topic ?? ""}
                  disabled={isSaving}
                  onChange={(event) =>
                    setValues((current) => ({ ...current, topic: event.target.value }))
                  }
                  placeholder="Current Electricity"
                />
                <datalist id="study-topics">
                  {(topicsQuery.data ?? []).map((topic: string) => (
                    <option key={topic} value={topic} />
                  ))}
                </datalist>
              </div>
            )}
          </div>
          {values.block_type === "mcq_test" && (
            <div>
              <label
                htmlFor="block-question-count"
                className="mb-2 block text-sm font-semibold text-slate-700 dark:text-slate-200"
              >
                Number of questions
              </label>
              <Input
                id="block-question-count"
                type="number"
                min="1"
                step="1"
                value={questionCount}
                disabled={isSaving}
                onChange={(event) => setQuestionCount(event.target.value)}
              />
            </div>
          )}
          <div>
            <label
              htmlFor="block-title"
              className="mb-2 block text-sm font-semibold text-slate-700 dark:text-slate-200"
            >
              Title
            </label>
            <Input
              id="block-title"
              value={values.title}
              disabled={isSaving}
              onChange={(event) =>
                setValues((current) => ({ ...current, title: event.target.value }))
              }
              placeholder="Review waves"
            />
          </div>
          <div>
            <label
              htmlFor="block-duration"
              className="mb-2 block text-sm font-semibold text-slate-700 dark:text-slate-200"
            >
              {values.block_type === "mcq_test" ? "Time limit in minutes" : "Duration in minutes"}
            </label>
            <Input
              id="block-duration"
              type="number"
              min="1"
              step="1"
              value={duration}
              disabled={isSaving}
              onChange={(event) => setDuration(event.target.value)}
            />
          </div>
          {(validationError || error) && (
            <p role="alert" className="text-sm font-medium text-red-600 dark:text-red-400">
              {validationError || error}
            </p>
          )}
          <div className="flex justify-end gap-3 border-t border-slate-200 pt-5 dark:border-slate-800">
            <Button
              type="button"
              variant="outline"
              disabled={isSaving}
              onClick={() => onOpenChange(false)}
            >
              Cancel
            </Button>
            <Button type="submit" disabled={isSaving} className="bg-blue-600 hover:bg-blue-700">
              {isSaving ? "Saving..." : "Save"}
            </Button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
}
