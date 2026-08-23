import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createFileRoute, useNavigate } from "@tanstack/react-router";

import ChatInput from "@/components/ai/ChatInput";
import MessageBubble from "@/components/ai/MessageBubble";
import TypingIndicator from "@/components/ai/TypingIndicator";
import NoteEditor from "@/components/notes/NoteEditor";
import {
  continuePersistentChat,
  createNote,
  getChat,
  getChatMessages,
  PersistentChatSendError,
  type PersistentChatMessage,
} from "@/lib/api";
import {
  chatQueryKey,
  clientMessageId,
  NEW_CHAT_NAVIGATION,
  reconcileChatMessages,
  responseBelongsToChat,
} from "@/lib/chat-presentation";
import { canSaveContextualAssistant, contextualNoteTitle } from "@/lib/contextual-chat";
import { messageCitations } from "@/lib/chat-citations";

export const Route = createFileRoute("/_authenticated/chat/$chatId")({
  component: ExistingChatRoute,
});

interface PendingSend {
  requestId: string;
  content: string;
  failed: boolean;
  errorCode?: string;
}

interface NoteDraft {
  messageId: string;
  content: string;
}

function ExistingChatRoute() {
  const { chatId } = Route.useParams();
  return <ExistingChatPage key={chatId} chatId={chatId} />;
}

function ExistingChatPage({ chatId }: { chatId: string }) {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [pending, setPending] = useState<PendingSend | null>(null);
  const [older, setOlder] = useState<PersistentChatMessage[]>([]);
  const [olderHasMore, setOlderHasMore] = useState<boolean | null>(null);
  const [loadingOlder, setLoadingOlder] = useState(false);
  const [noteDraft, setNoteDraft] = useState<NoteDraft | null>(null);
  const chat = useQuery({
    queryKey: ["chats", chatId],
    queryFn: () => getChat(chatId),
    retry: false,
  });
  const messages = useQuery({
    queryKey: chatQueryKey(chatId),
    queryFn: () => getChatMessages(chatId),
  });
  const persisted = useMemo(
    () => [...older, ...(messages.data?.items ?? [])],
    [older, messages.data],
  );
  const linkedContext = chat.data?.context?.available ? chat.data.context : null;
  const noteTitle = contextualNoteTitle(linkedContext);
  const saveNote = useMutation({
    mutationFn: (values: { title: string; content: string }) => {
      if (!linkedContext) throw new Error("Linked question is unavailable");
      return createNote({
        ...values,
        question_id: linkedContext.question_id,
        source_type: "ai",
      });
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["notes"] });
      setNoteDraft(null);
    },
  });

  const lastUserWithoutAssistant = useMemo(() => {
    const last = persisted[persisted.length - 1];
    return last?.role === "user" ? last : null;
  }, [persisted]);

  async function send(content: string, existingRequestId?: string) {
    const requestId = clientMessageId(existingRequestId);
    setPending({ requestId, content, failed: false });
    try {
      const response = await continuePersistentChat(chatId, requestId, content);
      if (!responseBelongsToChat(response, chatId)) return;
      queryClient.setQueryData(
        chatQueryKey(chatId),
        (current: { items: PersistentChatMessage[]; has_more: boolean } | undefined) => ({
          items: reconcileChatMessages(current?.items ?? [], response),
          has_more: current?.has_more ?? false,
        }),
      );
      setPending(null);
      await queryClient.invalidateQueries({ queryKey: ["chats"] });
    } catch (error) {
      if (error instanceof PersistentChatSendError) {
        if (error.userMessage) {
          queryClient.setQueryData(
            chatQueryKey(chatId),
            (current: { items: PersistentChatMessage[]; has_more: boolean } | undefined) => ({
              items: [
                ...(current?.items ?? []).filter((item) => item.request_id !== requestId),
                error.userMessage as PersistentChatMessage,
              ],
              has_more: current?.has_more ?? false,
            }),
          );
        }
      }
      await queryClient.invalidateQueries({ queryKey: ["chats"] });
      setPending({
        requestId,
        content,
        failed: true,
        errorCode: error instanceof PersistentChatSendError ? error.code : undefined,
      });
    }
  }

  async function loadOlder() {
    const first = persisted[0];
    if (!first) return;
    setLoadingOlder(true);
    try {
      const page = await getChatMessages(chatId, 50, first.id);
      setOlder((current) => [...page.items, ...current]);
      setOlderHasMore(page.has_more);
    } finally {
      setLoadingOlder(false);
    }
  }

  if (chat.isLoading || messages.isLoading)
    return <p className="m-auto text-slate-400">Loading conversation…</p>;
  if (chat.isError || messages.isError) {
    const stale = chat.error instanceof Error && chat.error.message.includes("404");
    return (
      <div className="m-auto text-center">
        <p className="text-slate-600 dark:text-slate-300">
          {stale ? "This chat is unavailable." : "Could not load this conversation."}
        </p>
        <button
          onClick={() => (stale ? void navigate(NEW_CHAT_NAVIGATION) : void messages.refetch())}
          className="mt-3 font-semibold text-blue-600"
        >
          {stale ? "Start a new chat" : "Retry"}
        </button>
      </div>
    );
  }

  const retryMessage = pending?.failed
    ? pending
    : lastUserWithoutAssistant
      ? {
          requestId: lastUserWithoutAssistant.request_id,
          content: lastUserWithoutAssistant.content,
          failed: true,
          errorCode: undefined,
        }
      : null;
  const optimisticVisible =
    pending && !persisted.some((item) => item.request_id === pending.requestId);

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className="mb-4 border-b border-slate-100 pb-3 dark:border-slate-800">
        <h2 className="truncate text-lg font-semibold text-slate-900 dark:text-white">
          {chat.data?.title}
        </h2>
        {linkedContext && (
          <div className="mt-2 inline-flex items-center gap-2 rounded-full bg-blue-50 px-3 py-1.5 text-xs text-blue-700 dark:bg-blue-500/10 dark:text-blue-300">
            <span className="font-semibold">Linked question</span>
            <span aria-hidden="true">·</span>
            <span>
              {linkedContext.subject}
              {linkedContext.topic ? ` · ${linkedContext.topic}` : ""}
            </span>
          </div>
        )}
        {chat.data?.context_unavailable && (
          <p className="mt-2 text-xs font-medium text-amber-600 dark:text-amber-300">
            Linked question context is unavailable.
          </p>
        )}
      </div>
      <div className="flex min-h-0 flex-1 flex-col gap-5 overflow-y-auto pr-2">
        {(olderHasMore ?? messages.data?.has_more) && (
          <button
            disabled={loadingOlder}
            onClick={() => void loadOlder()}
            className="mx-auto text-sm font-medium text-blue-600"
          >
            {loadingOlder ? "Loading…" : "Load older messages"}
          </button>
        )}
        {persisted.map((message) => (
          <MessageBubble
            key={message.id}
            role={message.role}
            message={message.content}
            citations={messageCitations(message)}
            onSaveAsNote={
              canSaveContextualAssistant(message.role, linkedContext)
                ? () => {
                    saveNote.reset();
                    setNoteDraft({ messageId: message.id, content: message.content });
                  }
                : undefined
            }
          />
        ))}
        {optimisticVisible && <MessageBubble role="user" message={pending.content} />}
        {pending && !pending.failed && <TypingIndicator />}
        {retryMessage && (
          <div className="rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900 dark:border-amber-900 dark:bg-amber-950/30 dark:text-amber-200">
            {retryMessage.errorCode === "CONTEXT_UNAVAILABLE" || chat.data?.context_unavailable
              ? "The linked question context is unavailable."
              : "Ustad could not answer yet."}
            {retryMessage.errorCode !== "CONTEXT_UNAVAILABLE" &&
              !chat.data?.context_unavailable && (
                <button
                  disabled={pending !== null && !pending.failed}
                  onClick={() => void send(retryMessage.content, retryMessage.requestId)}
                  className="ml-2 font-semibold underline"
                >
                  Retry
                </button>
              )}
          </div>
        )}
      </div>
      <div className="mt-5">
        <ChatInput onSend={send} disabled={pending !== null} />
      </div>
      <NoteEditor
        open={noteDraft !== null}
        heading="Save Ustad response as a note"
        initialTitle={noteTitle}
        initialContent={noteDraft?.content ?? ""}
        isSaving={saveNote.isPending}
        error={saveNote.isError ? saveNote.error.message : null}
        onOpenChange={(open) => !open && setNoteDraft(null)}
        onSave={(values) => saveNote.mutate(values)}
      />
    </div>
  );
}
