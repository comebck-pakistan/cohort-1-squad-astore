import { useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { createFileRoute, useNavigate } from "@tanstack/react-router";

import ChatInput from "@/components/ai/ChatInput";
import MessageBubble from "@/components/ai/MessageBubble";
import SuggestedPromptGrid from "@/components/ai/SuggestedPromptGrid";
import WelcomeCard from "@/components/ai/WelcomeCard";
import { createPersistentChat, PersistentChatSendError } from "@/lib/api";
import { clientMessageId } from "@/lib/chat-presentation";

export const Route = createFileRoute("/_authenticated/chat/")({ component: NewChatPage });

function NewChatPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [pending, setPending] = useState<{
    requestId: string;
    content: string;
    chatId?: string;
  } | null>(null);
  const [sending, setSending] = useState(false);
  const [failed, setFailed] = useState(false);

  async function send(content: string, existingRequestId?: string) {
    const requestId = clientMessageId(existingRequestId);
    setPending((current) => current ?? { requestId, content });
    setFailed(false);
    setSending(true);
    try {
      const response = await createPersistentChat(requestId, content);
      await queryClient.invalidateQueries({ queryKey: ["chats"] });
      await navigate({ to: "/chat/$chatId", params: { chatId: response.chat.id } });
    } catch (error) {
      if (error instanceof PersistentChatSendError && error.chatId) {
        setPending({ requestId, content, chatId: error.chatId });
        await queryClient.invalidateQueries({ queryKey: ["chats"] });
      }
      setFailed(true);
    } finally {
      setSending(false);
    }
  }

  if (pending) {
    return (
      <div className="flex min-h-0 flex-1 flex-col">
        <div className="flex-1 space-y-5 overflow-y-auto">
          <MessageBubble role="user" message={pending.content} />
          {sending && <p className="text-sm text-slate-400">Ustad is thinking…</p>}
          {failed && (
            <div className="rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900 dark:border-amber-900 dark:bg-amber-950/30 dark:text-amber-200">
              Ustad could not answer yet. Your message was kept.
              <button
                onClick={() => void send(pending.content, pending.requestId)}
                className="ml-2 font-semibold underline"
              >
                Retry
              </button>
            </div>
          )}
        </div>
        <ChatInput onSend={send} disabled />
      </div>
    );
  }

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className="flex-1 overflow-y-auto">
        <WelcomeCard />
        <div className="mt-8">
          <SuggestedPromptGrid onPromptSelect={send} />
        </div>
      </div>
      <div className="mt-6">
        <ChatInput onSend={send} disabled={sending} />
      </div>
    </div>
  );
}
