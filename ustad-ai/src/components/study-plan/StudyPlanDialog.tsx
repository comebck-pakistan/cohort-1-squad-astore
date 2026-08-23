import { useEffect, useState, type FormEvent } from "react";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import type { StudyPlanInput } from "@/lib/api";

interface StudyPlanDialogProps {
  open: boolean;
  heading: string;
  initialValues?: StudyPlanInput;
  isSaving: boolean;
  error?: string | null;
  onOpenChange: (open: boolean) => void;
  onSave: (values: StudyPlanInput) => void;
}

const emptyValues: StudyPlanInput = { title: "", start_date: "", end_date: "" };

export default function StudyPlanDialog({
  open,
  heading,
  initialValues = emptyValues,
  isSaving,
  error,
  onOpenChange,
  onSave,
}: StudyPlanDialogProps) {
  const [values, setValues] = useState(initialValues);
  const [validationError, setValidationError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setValues(initialValues);
    setValidationError(null);
  }, [initialValues, open]);

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const title = values.title.trim();
    if (!title || !values.start_date || !values.end_date) {
      setValidationError("Add a title, start date, and end date.");
      return;
    }
    if (values.end_date < values.start_date) {
      setValidationError("End date cannot be before the start date.");
      return;
    }
    setValidationError(null);
    onSave({ ...values, title });
  }

  return (
    <Dialog open={open} onOpenChange={(next) => !isSaving && onOpenChange(next)}>
      <DialogContent className="border-slate-200 bg-white sm:max-w-lg dark:border-slate-800 dark:bg-slate-900">
        <DialogHeader>
          <DialogTitle className="text-2xl text-slate-900 dark:text-white">{heading}</DialogTitle>
          <DialogDescription>Set the overall preparation period for this plan.</DialogDescription>
        </DialogHeader>
        <form className="space-y-5" onSubmit={submit}>
          <div>
            <label
              htmlFor="plan-title"
              className="mb-2 block text-sm font-semibold text-slate-700 dark:text-slate-200"
            >
              Plan title
            </label>
            <Input
              id="plan-title"
              value={values.title}
              onChange={(event) =>
                setValues((current) => ({ ...current, title: event.target.value }))
              }
              placeholder="My MDCAT study plan"
              disabled={isSaving}
              autoFocus
            />
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label
                htmlFor="plan-start"
                className="mb-2 block text-sm font-semibold text-slate-700 dark:text-slate-200"
              >
                Start date
              </label>
              <Input
                id="plan-start"
                type="date"
                value={values.start_date}
                onChange={(event) =>
                  setValues((current) => ({ ...current, start_date: event.target.value }))
                }
                disabled={isSaving}
              />
            </div>
            <div>
              <label
                htmlFor="plan-end"
                className="mb-2 block text-sm font-semibold text-slate-700 dark:text-slate-200"
              >
                End date
              </label>
              <Input
                id="plan-end"
                type="date"
                value={values.end_date}
                onChange={(event) =>
                  setValues((current) => ({ ...current, end_date: event.target.value }))
                }
                disabled={isSaving}
              />
            </div>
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
