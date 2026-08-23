import { Bot, Copy, NotebookPen, User } from "lucide-react";

import MarkdownContent from "./MarkdownContent";
import type { ChatCitation } from "@/lib/api";
import { citationDetails, citationPublication } from "@/lib/chat-citations";

interface MessageBubbleProps {
  role: "user" | "assistant";
  message: string;
  onSaveAsNote?: () => void;
  citations?: ChatCitation[];
}

export default function MessageBubble({
  role,
  message,
  onSaveAsNote,
  citations = [],
}: MessageBubbleProps) {
  const isUser = role === "user";

  async function copyMessage() {
    try {
      await navigator.clipboard.writeText(message);
    } catch (err) {
      console.error(err);
    }
  }

  return (
    <div className={`flex items-start gap-4 ${isUser ? "justify-end" : "justify-start"}`}>
      {/* AI Avatar */}

      {!isUser && (
        <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-blue-600 text-white shadow-md">
          <Bot size={20} />
        </div>
      )}

      {/* Bubble */}

      <div
        className={`group relative max-w-3xl rounded-3xl px-6 py-5 shadow-sm transition-all duration-300

        ${
          isUser
            ? "bg-blue-600 text-white"
            : "border border-slate-200 bg-white text-slate-900 dark:border-slate-700 dark:bg-slate-900 dark:text-white"
        }`}
      >
        {/* Role */}

        <div
          className={`mb-3 text-xs font-bold uppercase tracking-[0.18em]

          ${isUser ? "text-blue-100" : "text-slate-400"}`}
        >
          {isUser ? "You" : "Ustad AI"}
        </div>

        {/* Message */}

        {isUser ? (
          <p className="whitespace-pre-wrap leading-8">{message}</p>
        ) : (
          <MarkdownContent content={message} />
        )}

        {!isUser && citations.length > 0 && (
          <div className="mt-5 border-t border-slate-200 pt-4 dark:border-slate-700">
            <p className="mb-2 text-xs font-bold uppercase tracking-[0.16em] text-slate-500 dark:text-slate-400">
              Sources
            </p>
            <ol className="space-y-2 text-xs leading-5 text-slate-600 dark:text-slate-300">
              {citations.map((citation) => {
                const details = citationDetails(citation);
                const publication = citationPublication(citation);
                return (
                  <li key={`${citation.document_id}:${citation.chunk_id}`}>
                    <span className="font-semibold text-slate-800 dark:text-slate-100">
                      [{citation.source_number}] {citation.title}
                    </span>
                    {details.length > 0 && <span> · {details.join(" · ")}</span>}
                    {publication && (
                      <div className="text-slate-500 dark:text-slate-400">{publication}</div>
                    )}
                  </li>
                );
              })}
            </ol>
          </div>
        )}

        {/* Copy */}

        {!isUser && (
          <div className="absolute right-4 top-4 flex items-center gap-2 opacity-0 transition-all duration-300 group-hover:opacity-100 group-focus-within:opacity-100">
            {onSaveAsNote && (
              <button
                type="button"
                onClick={onSaveAsNote}
                aria-label="Save this response as a note"
                className="inline-flex items-center gap-1 text-xs font-semibold text-slate-400 hover:text-blue-600 dark:hover:text-blue-400"
              >
                <NotebookPen size={15} />
                Save as Note
              </button>
            )}
            <button type="button" onClick={copyMessage} aria-label="Copy response">
              <Copy
                size={16}
                className="text-slate-400 hover:text-blue-600 dark:hover:text-blue-400"
              />
            </button>
          </div>
        )}
      </div>

      {/* User Avatar */}

      {isUser && (
        <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-slate-900 text-white shadow-md dark:bg-slate-700">
          <User size={20} />
        </div>
      )}
    </div>
  );
}
