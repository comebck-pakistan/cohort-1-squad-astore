import { useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "@tanstack/react-router";
import { Sparkles } from "lucide-react";

import { createPersistentChat, PersistentChatSendError, type ChatContextRequest } from "@/lib/api";
import { clientMessageId } from "@/lib/chat-presentation";

interface ContextualChatButtonProps {
  label: string;
  prompt: string;
  context: ChatContextRequest;
  className?: string;
}

export default function ContextualChatButton({
  label,
  prompt,
  context,
  className,
}: ContextualChatButtonProps) {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [pending, setPending] = useState(false);
  const [error, setError] = useState(false);
  const [requestId, setRequestId] = useState<string | null>(null);

  async function launch() {
    if (pending) return;
    const canonicalRequestId = requestId ?? clientMessageId();
    setRequestId(canonicalRequestId);
    setPending(true);
    setError(false);
    try {
      const response = await createPersistentChat(canonicalRequestId, prompt, context);
      await queryClient.invalidateQueries({ queryKey: ["chats"] });
      await navigate({ to: "/chat/$chatId", params: { chatId: response.chat.id } });
    } catch (requestError) {
      if (requestError instanceof PersistentChatSendError && requestError.chatId) {
        await queryClient.invalidateQueries({ queryKey: ["chats"] });
        await navigate({ to: "/chat/$chatId", params: { chatId: requestError.chatId } });
        return;
      }
      setError(true);
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="flex flex-col items-end gap-1">
      <button
        type="button"
        disabled={pending}
        onClick={() => void launch()}
        className={
          className ??
          "inline-flex h-9 items-center gap-2 rounded-xl border border-blue-200 px-3 text-sm font-semibold text-blue-600 transition hover:bg-blue-50 disabled:opacity-60 dark:border-blue-500/30 dark:text-blue-300 dark:hover:bg-blue-500/10"
        }
      >
        <Sparkles className="h-4 w-4" aria-hidden="true" />
        {pending ? "Opening Ustad…" : label}
      </button>
      {error && <span className="text-xs font-medium text-red-600">Could not open Ustad.</span>}
    </div>
  );
}
