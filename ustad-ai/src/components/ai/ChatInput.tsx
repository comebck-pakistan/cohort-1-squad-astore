import {
  Paperclip,
  SendHorizontal,
} from "lucide-react";
import { useState } from "react";

interface ChatInputProps {
  disabled?: boolean;
  placeholder?: string;
  onSend?: (message: string) => void;
}

export default function ChatInput({
  disabled = false,
  placeholder = "Ask Ustad AI anything about MDCAT...",
  onSend,
}: ChatInputProps) {
  const [message, setMessage] = useState("");

  function handleSend() {
    if (!message.trim() || disabled) return;

    onSend?.(message.trim());

    setMessage("");
  }

  function handleKeyDown(
    e: React.KeyboardEvent<HTMLTextAreaElement>
  ) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  }

  return (
    <div className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">

      <textarea
        rows={3}
        value={message}
        onChange={(e) => setMessage(e.target.value)}
        onKeyDown={handleKeyDown}
        placeholder={placeholder}
        className="w-full resize-none border-none bg-transparent text-slate-900 outline-none placeholder:text-slate-400 dark:text-white dark:placeholder:text-slate-500"
      />

      <div className="mt-5 flex items-center justify-between">

        {/* Left Buttons */}

        <div className="flex items-center gap-3">

          <button
            className="flex h-11 w-11 items-center justify-center rounded-2xl border border-slate-200 bg-slate-50 text-slate-500 transition-all duration-300 hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700"
          >
            <Paperclip size={18} />
          </button>

          <span className="hidden text-sm text-slate-400 md:block">

            Press Enter to send • Shift + Enter for a new line

          </span>

        </div>

        {/* Send */}

        <button
          onClick={handleSend}
          disabled={!message.trim() || disabled}
          className="flex items-center gap-2 rounded-2xl bg-blue-600 px-6 py-3 font-semibold text-white transition-all duration-300 hover:-translate-y-0.5 hover:bg-blue-700 hover:shadow-lg disabled:cursor-not-allowed disabled:opacity-50"
        >
          {disabled ? (
            <>
              <div className="h-4 w-4 animate-spin rounded-full border-2 border-white border-t-transparent" />

              Thinking...
            </>
          ) : (
            <>
              Send

              <SendHorizontal size={18} />
            </>
          )}
        </button>

      </div>

    </div>
  );
}