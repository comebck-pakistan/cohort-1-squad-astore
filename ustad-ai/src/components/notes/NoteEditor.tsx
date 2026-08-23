import { useEffect, useState, type FormEvent } from "react";
import { Link2, Trash2 } from "lucide-react";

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
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import type { NoteQuestionContext } from "@/lib/api";

interface NoteEditorProps {
  open: boolean;
  heading: string;
  initialTitle: string;
  initialContent: string;
  linkedQuestion?: NoteQuestionContext | null;
  isSaving: boolean;
  isDeleting?: boolean;
  error?: string | null;
  canDelete?: boolean;
  onOpenChange: (open: boolean) => void;
  onSave: (values: { title: string; content: string }) => void;
  onDelete?: () => void;
}

export default function NoteEditor({
  open,
  heading,
  initialTitle,
  initialContent,
  linkedQuestion,
  isSaving,
  isDeleting = false,
  error,
  canDelete = false,
  onOpenChange,
  onSave,
  onDelete,
}: NoteEditorProps) {
  const [title, setTitle] = useState(initialTitle);
  const [content, setContent] = useState(initialContent);
  const [validationError, setValidationError] = useState<string | null>(null);
  const [confirmDelete, setConfirmDelete] = useState(false);

  useEffect(() => {
    if (!open) {
      setConfirmDelete(false);
      return;
    }
    setTitle(initialTitle);
    setContent(initialContent);
    setValidationError(null);
  }, [initialContent, initialTitle, open]);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const cleanTitle = title.trim();
    const cleanContent = content.trim();
    if (!cleanTitle || !cleanContent) {
      setValidationError("Add both a title and a note before saving.");
      return;
    }
    setValidationError(null);
    onSave({ title: cleanTitle, content: cleanContent });
  }

  const pending = isSaving || isDeleting;

  return (
    <>
      <Dialog open={open} onOpenChange={(next) => !pending && onOpenChange(next)}>
        <DialogContent className="max-h-[90vh] overflow-y-auto border-slate-200 bg-white sm:max-w-2xl dark:border-slate-800 dark:bg-slate-900">
          <DialogHeader>
            <DialogTitle className="text-2xl text-slate-900 dark:text-white">{heading}</DialogTitle>
            <DialogDescription>Keep it simple for now—plain text is perfect.</DialogDescription>
          </DialogHeader>

          {linkedQuestion && (
            <div className="rounded-2xl border border-blue-100 bg-blue-50 p-4 dark:border-blue-500/20 dark:bg-blue-500/10">
              <div className="flex items-center gap-2 text-sm font-bold text-blue-800 dark:text-blue-200">
                <Link2 className="h-4 w-4" aria-hidden="true" />
                Linked MCQ — {linkedQuestion.subject} · {linkedQuestion.topic}
              </div>
              <p className="mt-2 text-sm leading-6 text-blue-900/80 dark:text-blue-100/80">
                “{linkedQuestion.question}”
              </p>
              <p className="mt-2 text-sm text-blue-900/80 dark:text-blue-100/80">
                <span className="font-semibold">Correct answer:</span>{" "}
                {linkedQuestion.correct_answer}
              </p>
            </div>
          )}

          <form className="space-y-5" onSubmit={handleSubmit}>
            <div>
              <label
                htmlFor="note-title"
                className="mb-2 block text-sm font-semibold text-slate-700 dark:text-slate-200"
              >
                Title
              </label>
              <Input
                id="note-title"
                value={title}
                onChange={(event) => setTitle(event.target.value)}
                placeholder="Give your note a title"
                disabled={pending}
                autoFocus
                className="h-11"
              />
            </div>

            <div>
              <label
                htmlFor="note-content"
                className="mb-2 block text-sm font-semibold text-slate-700 dark:text-slate-200"
              >
                Note
              </label>
              <Textarea
                id="note-content"
                value={content}
                onChange={(event) => setContent(event.target.value)}
                placeholder="Write your note..."
                disabled={pending}
                className="min-h-56 resize-y leading-6"
              />
            </div>

            {(validationError || error) && (
              <p role="alert" className="text-sm font-medium text-red-600 dark:text-red-400">
                {validationError || error}
              </p>
            )}

            <div className="flex flex-col-reverse gap-3 border-t border-slate-200 pt-5 sm:flex-row sm:items-center dark:border-slate-800">
              {canDelete && (
                <Button
                  type="button"
                  variant="ghost"
                  disabled={pending}
                  onClick={() => setConfirmDelete(true)}
                  className="text-red-600 hover:bg-red-50 hover:text-red-700 dark:text-red-400 dark:hover:bg-red-500/10"
                >
                  <Trash2 aria-hidden="true" />
                  Delete
                </Button>
              )}
              <div className="flex flex-1 justify-end gap-3">
                <Button
                  type="button"
                  variant="outline"
                  disabled={pending}
                  onClick={() => onOpenChange(false)}
                >
                  Cancel
                </Button>
                <Button type="submit" disabled={pending} className="bg-blue-600 hover:bg-blue-700">
                  {isSaving ? "Saving..." : "Save"}
                </Button>
              </div>
            </div>
          </form>
        </DialogContent>
      </Dialog>

      <AlertDialog
        open={confirmDelete}
        onOpenChange={(next) => !isDeleting && setConfirmDelete(next)}
      >
        <AlertDialogContent className="border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <AlertDialogHeader>
            <AlertDialogTitle>Delete this note?</AlertDialogTitle>
            <AlertDialogDescription>
              This permanently deletes the note. The linked MCQ, if any, is not affected.
            </AlertDialogDescription>
          </AlertDialogHeader>
          {error && (
            <p role="alert" className="text-sm font-medium text-red-600 dark:text-red-400">
              {error}
            </p>
          )}
          <AlertDialogFooter>
            <AlertDialogCancel disabled={isDeleting}>Keep note</AlertDialogCancel>
            <AlertDialogAction
              disabled={isDeleting}
              onClick={(event) => {
                event.preventDefault();
                onDelete?.();
              }}
              className="bg-red-600 text-white hover:bg-red-700"
            >
              {isDeleting ? "Deleting..." : "Delete note"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </>
  );
}
