import { useQuery, useQueryClient } from "@tanstack/react-query";
import { createFileRoute, Outlet, useNavigate, useRouterState } from "@tanstack/react-router";
import { Trash2 } from "lucide-react";
import { useState } from "react";

import ChatHeader from "@/components/ai/ChatHeader";
import ConversationRail from "@/components/ai/ConversationRail";
import { deletePersistentChat, listChats } from "@/lib/api";
import { chatScreenKey, NEW_CHAT_NAVIGATION } from "@/lib/chat-presentation";

export const Route = createFileRoute("/_authenticated/chat")({
  head: () => ({ meta: [{ title: "AI Tutor • Ustad AI" }] }),
  component: PersistentChatLayout,
});

function PersistentChatLayout() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [mobileDeleteError, setMobileDeleteError] = useState(false);
  const selectedId = useRouterState({
    select: (state) => state.location.pathname.split("/chat/")[1],
  });
  const chats = useQuery({ queryKey: ["chats"], queryFn: () => listChats() });
  const selectedChat = chats.data?.items.find((chat) => chat.id === selectedId);

  async function deleteSelected() {
    if (!selectedChat || !window.confirm(`Delete “${selectedChat.title}”? This cannot be undone.`))
      return;
    setMobileDeleteError(false);
    try {
      await deletePersistentChat(selectedChat.id);
      await queryClient.invalidateQueries({ queryKey: ["chats"] });
      await navigate(NEW_CHAT_NAVIGATION);
    } catch {
      setMobileDeleteError(true);
    }
  }

  return (
    <div className="mx-auto flex h-full min-h-0 w-full max-w-7xl flex-col">
      <ChatHeader />
      <div className="mt-4 flex items-center gap-3 lg:hidden">
        <button
          onClick={() => void navigate(NEW_CHAT_NAVIGATION)}
          className="rounded-xl bg-blue-600 px-4 py-2 text-sm font-semibold text-white"
        >
          + New Chat
        </button>
        <select
          aria-label="Choose conversation"
          value={selectedId || ""}
          onChange={(event) =>
            void navigate(
              event.target.value
                ? { to: "/chat/$chatId", params: { chatId: event.target.value } }
                : NEW_CHAT_NAVIGATION,
            )
          }
          className="min-w-0 flex-1 rounded-xl border border-slate-200 bg-white px-3 py-2 dark:border-slate-700 dark:bg-slate-900"
        >
          <option value="">Choose a conversation</option>
          {(chats.data?.items ?? []).map((chat) => (
            <option key={chat.id} value={chat.id}>
              {chat.title}
            </option>
          ))}
        </select>
        {selectedChat && (
          <button
            aria-label="Delete selected chat"
            onClick={() => void deleteSelected()}
            className="rounded-xl border border-slate-200 p-2 text-slate-500 hover:text-red-600 dark:border-slate-700"
          >
            <Trash2 size={18} />
          </button>
        )}
      </div>
      {mobileDeleteError && (
        <p className="mt-2 text-sm text-red-600 lg:hidden">
          Could not delete that chat. Try again.
        </p>
      )}
      <div className="mt-6 flex min-h-0 flex-1 gap-6">
        <ConversationRail
          chats={chats.data?.items ?? []}
          selectedId={selectedId}
          loading={chats.isLoading}
          error={chats.isError}
          onRetry={() => void chats.refetch()}
          onChanged={() => void queryClient.invalidateQueries({ queryKey: ["chats"] })}
        />
        <main className="flex min-h-[32rem] min-w-0 flex-1 flex-col rounded-3xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <Outlet key={chatScreenKey(selectedId)} />
        </main>
      </div>
    </div>
  );
}
