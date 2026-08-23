import type { ChatSendResponse, PersistentChat, PersistentChatMessage } from "./api";

export type ChatGroup = "Today" | "Yesterday" | "Older";

export const NEW_CHAT_NAVIGATION = { to: "/chat", reloadDocument: true } as const;

export function groupChats(chats: PersistentChat[], now = new Date()) {
  const startToday = new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime();
  const startYesterday = startToday - 86_400_000;
  const groups: Record<ChatGroup, PersistentChat[]> = { Today: [], Yesterday: [], Older: [] };
  for (const chat of chats) {
    const timestamp = new Date(chat.updated_at).getTime();
    const group: ChatGroup =
      timestamp >= startToday ? "Today" : timestamp >= startYesterday ? "Yesterday" : "Older";
    groups[group].push(chat);
  }
  return groups;
}

export function reconcileChatMessages(
  current: PersistentChatMessage[],
  response: ChatSendResponse,
) {
  return [
    ...current.filter((item) => item.request_id !== response.user_message.request_id),
    response.user_message,
    response.assistant_message,
  ];
}

export function chatQueryKey(chatId: string) {
  return ["chats", chatId, "messages"] as const;
}

export function responseBelongsToChat(response: ChatSendResponse, chatId: string) {
  return (
    response.chat.id === chatId &&
    response.user_message.chat_id === chatId &&
    response.assistant_message.chat_id === chatId
  );
}

export function chatScreenKey(chatId?: string) {
  return chatId ? `chat:${chatId}` : "new-chat";
}

export function clientMessageId(existing?: string) {
  return existing ?? crypto.randomUUID();
}
