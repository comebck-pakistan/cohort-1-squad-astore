import { Link, useNavigate } from "@tanstack/react-router";
import { MessageSquare, Plus, Trash2 } from "lucide-react";
import { useState } from "react";

import type { PersistentChat } from "@/lib/api";
import { deletePersistentChat } from "@/lib/api";
import { groupChats, NEW_CHAT_NAVIGATION, type ChatGroup } from "@/lib/chat-presentation";

interface Props {
  chats: PersistentChat[];
  selectedId?: string;
  loading: boolean;
  error: boolean;
  onRetry: () => void;
  onChanged: () => void;
}

const labels: ChatGroup[] = ["Today", "Yesterday", "Older"];

export default function ConversationRail({
  chats,
  selectedId,
  loading,
  error,
  onRetry,
  onChanged,
}: Props) {
  const navigate = useNavigate();
  const groups = groupChats(chats);
  const [deleteError, setDeleteError] = useState(false);

  async function remove(chat: PersistentChat) {
    if (!window.confirm(`Delete “${chat.title}”? This cannot be undone.`)) return;
    setDeleteError(false);
    try {
      await deletePersistentChat(chat.id);
      onChanged();
      if (selectedId === chat.id) await navigate(NEW_CHAT_NAVIGATION);
    } catch {
      setDeleteError(true);
    }
  }

  return (
    <aside className="hidden w-72 shrink-0 rounded-3xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900 lg:block">
      <Link
        {...NEW_CHAT_NAVIGATION}
        className="flex w-full items-center justify-center gap-2 rounded-2xl bg-blue-600 px-4 py-3 font-semibold text-white hover:bg-blue-700"
      >
        <Plus size={18} /> New Chat
      </Link>
      <div className="mt-5 max-h-[calc(100vh-19rem)] overflow-y-auto">
        {loading && <p className="px-2 text-sm text-slate-400">Loading chats…</p>}
        {error && (
          <button onClick={onRetry} className="px-2 text-sm font-medium text-red-600">
            Could not load chats. Retry
          </button>
        )}
        {deleteError && (
          <p className="mb-3 px-2 text-sm text-red-600">Could not delete that chat. Try again.</p>
        )}
        {!loading && !error && chats.length === 0 && (
          <p className="px-2 text-sm text-slate-400">Your conversations will appear here.</p>
        )}
        {labels.map(
          (label) =>
            groups[label].length > 0 && (
              <section key={label} className="mb-5">
                <h2 className="mb-2 px-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
                  {label}
                </h2>
                <div className="space-y-1">
                  {groups[label].map((chat) => (
                    <div
                      key={chat.id}
                      className={`group flex items-center rounded-xl ${selectedId === chat.id ? "bg-blue-50 dark:bg-blue-950/40" : "hover:bg-slate-50 dark:hover:bg-slate-800"}`}
                    >
                      <Link
                        to="/chat/$chatId"
                        params={{ chatId: chat.id }}
                        className="flex min-w-0 flex-1 items-center gap-2 px-3 py-2.5 text-sm text-slate-700 dark:text-slate-200"
                      >
                        <MessageSquare size={15} className="shrink-0" />
                        <span className="truncate">{chat.title}</span>
                      </Link>
                      <button
                        aria-label={`Delete ${chat.title}`}
                        onClick={() => void remove(chat)}
                        className="mr-2 rounded p-1 text-slate-400 opacity-0 hover:text-red-600 group-hover:opacity-100 focus:opacity-100"
                      >
                        <Trash2 size={15} />
                      </button>
                    </div>
                  ))}
                </div>
              </section>
            ),
        )}
      </div>
    </aside>
  );
}
