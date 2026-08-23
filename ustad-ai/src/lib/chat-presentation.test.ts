import assert from "node:assert/strict";

import {
  chatQueryKey,
  chatScreenKey,
  clientMessageId,
  groupChats,
  NEW_CHAT_NAVIGATION,
  reconcileChatMessages,
  responseBelongsToChat,
} from "./chat-presentation.ts";

const now = new Date("2026-08-23T12:00:00Z");
const base = { id: "id", title: "Chat", created_at: now.toISOString() };
const groups = groupChats(
  [
    { ...base, id: "today", updated_at: "2026-08-23T08:00:00Z" },
    { ...base, id: "yesterday", updated_at: "2026-08-22T08:00:00Z" },
    { ...base, id: "older", updated_at: "2026-08-20T08:00:00Z" },
  ],
  now,
);

assert.deepEqual(
  groups.Today.map((chat) => chat.id),
  ["today"],
);
assert.deepEqual(
  groups.Yesterday.map((chat) => chat.id),
  ["yesterday"],
);
assert.deepEqual(
  groups.Older.map((chat) => chat.id),
  ["older"],
);

console.log("chat presentation tests passed");

const message = {
  id: "user-id",
  chat_id: "chat-id",
  request_id: "request-id",
  role: "user" as const,
  content: "Question",
  metadata: {},
  created_at: now.toISOString(),
};
const assistant = { ...message, id: "assistant-id", role: "assistant" as const, content: "Answer" };
const reconciled = reconcileChatMessages([{ ...message, id: "optimistic-id" }], {
  chat: { ...base, id: "chat-id", updated_at: now.toISOString() },
  user_message: message,
  assistant_message: assistant,
  status: "completed",
});
assert.deepEqual(
  reconciled.map((item) => item.id),
  ["user-id", "assistant-id"],
);
assert.equal(clientMessageId("request-id"), "request-id");
assert.deepEqual(chatQueryKey("chat-a"), ["chats", "chat-a", "messages"]);
assert.notDeepEqual(chatQueryKey("chat-a"), chatQueryKey("chat-b"));
const canonicalResponse = {
  chat: { ...base, id: "chat-id", updated_at: now.toISOString() },
  user_message: message,
  assistant_message: assistant,
  status: "completed" as const,
};
assert.equal(responseBelongsToChat(canonicalResponse, "chat-id"), true);
assert.equal(responseBelongsToChat(canonicalResponse, "another-chat"), false);
assert.equal(chatScreenKey("chat-a"), "chat:chat-a");
assert.equal(chatScreenKey(), "new-chat");
assert.notEqual(chatScreenKey("chat-a"), chatScreenKey());
assert.notEqual(chatScreenKey("chat-a"), chatScreenKey("chat-b"));
assert.deepEqual(NEW_CHAT_NAVIGATION, { to: "/chat", reloadDocument: true });
