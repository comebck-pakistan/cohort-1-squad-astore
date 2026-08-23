import { supabase } from "@/integrations/supabase/client";

const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

let hasWarmedUpBackend = false;

export function warmUpBackend() {
  if (typeof window === "undefined" || hasWarmedUpBackend) return;

  hasWarmedUpBackend = true;
  void fetch(`${API}/`).catch(() => undefined);
}

async function authFetch(url: string, options: RequestInit = {}) {
  const {
    data: { session },
  } = await supabase.auth.getSession();

  const headers = new Headers(options.headers);

  headers.set("Content-Type", "application/json");

  if (session?.access_token) {
    headers.set("Authorization", `Bearer ${session.access_token}`);
  }

  return fetch(url, {
    ...options,
    headers,
  });
}

export async function getSubjects() {
  const res = await fetch(`${API}/subjects`);
  return await res.json();
}

export async function getTopics(subject: string) {
  const res = await fetch(`${API}/topics/${subject}`);
  return await res.json();
}

export async function startTest(subject: string, count = 10, topic?: string) {
  const params = new URLSearchParams({
    subject,
    count: String(count),
  });

  if (topic) {
    params.set("topic", topic);
  }

  const res = await fetch(`${API}/start-test?${params.toString()}`);

  if (!res.ok) {
    throw new Error(`Failed to start test: ${res.status}`);
  }

  return await res.json();
}

export async function submitTest(data: {
  subject: string;
  answers: Array<{ question_id: number; selected_option: number }>;
}) {
  const res = await authFetch(`${API}/submit-test`, {
    method: "POST",
    body: JSON.stringify(data),
  });

  if (!res.ok) {
    throw new Error("Failed to submit test");
  }

  return await res.json();
}

export async function getResults(id: number) {
  const res = await authFetch(`${API}/results/${id}`);

  if (!res.ok) {
    throw new Error(`Failed to load results: ${res.status}`);
  }

  return await res.json();
}

export async function getDashboard() {
  const {
    data: { session },
    error,
  } = await supabase.auth.getSession();

  console.log("SUPABASE SESSION:", session);
  console.log("SUPABASE SESSION ERROR:", error);

  const res = await authFetch(`${API}/dashboard`);

  if (!res.ok) {
    const text = await res.text();

    console.error("DASHBOARD API ERROR:", res.status, text);

    throw new Error("Failed to load dashboard");
  }

  return await res.json();
}

export async function getAttempts(limit = 20, offset = 0) {
  const params = new URLSearchParams({ limit: String(limit), offset: String(offset) });
  const res = await authFetch(`${API}/attempts?${params.toString()}`);

  if (!res.ok) {
    throw new Error(`Failed to load test history: ${res.status}`);
  }

  return await res.json();
}

export async function chat(message: string) {
  const res = await authFetch(`${API}/chat`, {
    method: "POST",
    body: JSON.stringify({
      message,
    }),
  });

  if (!res.ok) {
    if (res.status === 503) {
      throw new Error("AI_UNAVAILABLE");
    }
    throw new Error(`Failed to contact AI: ${res.status}`);
  }

  return await res.json();
}

export interface PersistentChat {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
}

export type ChatContextRequest =
  | { type: "attempt_question"; attempt_id: number; question_id: number }
  | { type: "saved_question"; question_id: number };

export interface PersistentChatContext {
  type: "attempt_question" | "saved_question";
  attempt_id: number | null;
  question_id: number;
  subject: string | null;
  topic: string | null;
  available: boolean;
}

export interface PersistentChatDetail extends PersistentChat {
  context: PersistentChatContext | null;
  context_unavailable: boolean;
}

export interface PersistentChatMessage {
  id: string;
  chat_id: string;
  request_id: string;
  role: "user" | "assistant";
  content: string;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface ChatCitation {
  source_number: number;
  document_id: string;
  chunk_id: string;
  title: string;
  source_type: string;
  publisher: string | null;
  edition: string | null;
  source_reference: string;
  subject: string | null;
  topic: string | null;
  chapter: string | null;
  section: string | null;
  page_start: number | null;
  page_end: number | null;
}

export interface ChatSendResponse {
  chat: PersistentChat;
  user_message: PersistentChatMessage;
  assistant_message: PersistentChatMessage;
  status: "completed";
}

export class PersistentChatSendError extends Error {
  constructor(
    message: string,
    public readonly chatId?: string,
    public readonly userMessage?: PersistentChatMessage,
    public readonly code?: string,
  ) {
    super(message);
  }
}

export async function listChats(limit = 50, offset = 0) {
  const response = await authFetch(`${API}/chats?limit=${limit}&offset=${offset}`);
  await requireOk(response, "Failed to load chats");
  return response.json() as Promise<{ items: PersistentChat[]; has_more: boolean }>;
}

export async function getChat(chatId: string) {
  const response = await authFetch(`${API}/chats/${chatId}`);
  await requireOk(response, "Failed to load chat");
  return response.json() as Promise<PersistentChatDetail>;
}

export async function getChatMessages(chatId: string, limit = 50, before?: string) {
  const params = new URLSearchParams({ limit: String(limit) });
  if (before) params.set("before", before);
  const response = await authFetch(`${API}/chats/${chatId}/messages?${params}`);
  await requireOk(response, "Failed to load chat messages");
  return response.json() as Promise<{ items: PersistentChatMessage[]; has_more: boolean }>;
}

async function parseChatSendResponse(response: Response): Promise<ChatSendResponse> {
  if (response.ok) return response.json() as Promise<ChatSendResponse>;
  if (response.status === 503 || response.status === 409) {
    const payload = (await response.json().catch(() => null)) as {
      detail?: {
        code?: string;
        chat_id?: string;
        user_message?: PersistentChatMessage;
      };
    } | null;
    throw new PersistentChatSendError(
      payload?.detail?.code ?? (response.status === 503 ? "AI_UNAVAILABLE" : "CHAT_CONFLICT"),
      payload?.detail?.chat_id,
      payload?.detail?.user_message,
      payload?.detail?.code,
    );
  }
  throw new PersistentChatSendError(`Failed to send chat message: ${response.status}`);
}

export async function createPersistentChat(
  clientMessageId: string,
  content: string,
  context?: ChatContextRequest,
) {
  const response = await authFetch(`${API}/chats`, {
    method: "POST",
    body: JSON.stringify({ client_message_id: clientMessageId, content, context }),
  });
  return parseChatSendResponse(response);
}

export async function continuePersistentChat(
  chatId: string,
  clientMessageId: string,
  content: string,
) {
  const response = await authFetch(`${API}/chats/${chatId}/messages`, {
    method: "POST",
    body: JSON.stringify({ client_message_id: clientMessageId, content }),
  });
  return parseChatSendResponse(response);
}

export async function deletePersistentChat(chatId: string) {
  const response = await authFetch(`${API}/chats/${chatId}`, { method: "DELETE" });
  await requireOk(response, "Failed to delete chat");
}

export interface PerformanceBreakdown {
  subject: string;
  topic?: string | null;
  attempted: number;
  correct: number;
  incorrect: number;
  accuracy: number;
}

export interface WeakTopic extends PerformanceBreakdown {
  topic: string;
  confidence: "reliable" | "insufficient_data";
}

export interface Insights {
  overall: {
    tests_taken: number;
    total_answered: number;
    total_correct: number;
    overall_question_accuracy: number;
  };
  subjects: PerformanceBreakdown[];
  topics: PerformanceBreakdown[];
  weak_topics: WeakTopic[];
  insufficient_data_topics: WeakTopic[];
  recent_performance: Array<{
    attempt_id: number;
    subject: string | null;
    score: number | null;
    total_questions: number | null;
    percentage: number;
    submitted_at: string;
  }>;
}

export async function getInsights(): Promise<Insights> {
  const response = await authFetch(`${API}/insights`);
  await requireOk(response, "Failed to load performance insights");
  return response.json();
}

export interface SavedQuestion {
  id: number;
  question_id: number;
  created_at: string;
  subject: string;
  topic: string;
  question: string;
  option_a: string;
  option_b: string;
  option_c: string;
  option_d: string;
  correct_option: number;
  difficulty: string | null;
  source: string | null;
  explanation: string | null;
}

export interface SavedQuestionFilters {
  subject?: string;
  topic?: string;
  limit?: number;
  offset?: number;
}

async function requireOk(response: Response, action: string) {
  if (!response.ok) {
    throw new Error(`${action}: ${response.status}`);
  }
  return response;
}

export async function getSavedQuestions(
  filters: SavedQuestionFilters = {},
): Promise<SavedQuestion[]> {
  const params = new URLSearchParams();
  if (filters.subject) params.set("subject", filters.subject);
  if (filters.topic) params.set("topic", filters.topic);
  if (filters.limit) params.set("limit", String(filters.limit));
  if (filters.offset !== undefined) params.set("offset", String(filters.offset));

  const query = params.toString();
  const response = await authFetch(`${API}/saved-questions${query ? `?${query}` : ""}`);
  await requireOk(response, "Failed to load saved questions");
  return response.json();
}

export async function getSavedQuestionIds(questionIds: number[]): Promise<number[]> {
  if (questionIds.length === 0) return [];

  const params = new URLSearchParams();
  [...new Set(questionIds)].forEach((id) => params.append("question_ids", String(id)));
  const response = await authFetch(`${API}/saved-questions/ids?${params.toString()}`);
  await requireOk(response, "Failed to load bookmark state");
  return response.json();
}

export async function saveQuestion(questionId: number): Promise<SavedQuestion> {
  const response = await authFetch(`${API}/saved-questions/${questionId}`, {
    method: "POST",
  });
  await requireOk(response, "Failed to save question");
  return response.json();
}

export async function removeSavedQuestion(questionId: number): Promise<void> {
  const response = await authFetch(`${API}/saved-questions/${questionId}`, {
    method: "DELETE",
  });
  await requireOk(response, "Failed to remove saved question");
}

export type NoteSourceType = "manual" | "mcq" | "ai";

export interface NoteQuestionContext {
  id: number;
  subject: string;
  topic: string;
  question: string;
  correct_answer: string;
}

export interface Note {
  id: number;
  title: string;
  content: string;
  question_id: number | null;
  source_type: NoteSourceType;
  created_at: string;
  updated_at: string;
  linked_question: NoteQuestionContext | null;
}

export interface NoteFilters {
  source_type?: NoteSourceType;
  search?: string;
  limit?: number;
  offset?: number;
}

export interface CreateNoteInput {
  title: string;
  content: string;
  question_id?: number;
  source_type?: NoteSourceType;
}

export interface UpdateNoteInput {
  title?: string;
  content?: string;
}

export async function getNotes(filters: NoteFilters = {}): Promise<Note[]> {
  const params = new URLSearchParams();
  if (filters.source_type) params.set("source_type", filters.source_type);
  if (filters.search) params.set("search", filters.search);
  if (filters.limit) params.set("limit", String(filters.limit));
  if (filters.offset !== undefined) params.set("offset", String(filters.offset));

  const query = params.toString();
  const response = await authFetch(`${API}/notes${query ? `?${query}` : ""}`);
  await requireOk(response, "Failed to load notes");
  return response.json();
}

export async function getNote(noteId: number): Promise<Note> {
  const response = await authFetch(`${API}/notes/${noteId}`);
  await requireOk(response, "Failed to load note");
  return response.json();
}

export async function createNote(input: CreateNoteInput): Promise<Note> {
  const response = await authFetch(`${API}/notes`, {
    method: "POST",
    body: JSON.stringify(input),
  });
  await requireOk(response, "Failed to create note");
  return response.json();
}

export async function updateNote(noteId: number, input: UpdateNoteInput): Promise<Note> {
  const response = await authFetch(`${API}/notes/${noteId}`, {
    method: "PATCH",
    body: JSON.stringify(input),
  });
  await requireOk(response, "Failed to update note");
  return response.json();
}

export async function deleteNote(noteId: number): Promise<void> {
  const response = await authFetch(`${API}/notes/${noteId}`, {
    method: "DELETE",
  });
  await requireOk(response, "Failed to delete note");
}

export interface StudyPlan {
  id: number;
  title: string;
  start_date: string;
  end_date: string;
  created_at: string;
  updated_at: string;
}

export interface StudyPlanInput {
  title: string;
  start_date: string;
  end_date: string;
}

export interface StudyBlock {
  id: number;
  plan_id: number;
  date: string;
  subject: string;
  topic: string | null;
  title: string;
  duration_minutes: number;
  block_type: "study" | "mcq_test";
  test_mode: "subject" | "topic" | null;
  question_count: number | null;
  completed: boolean;
  created_at: string;
  updated_at: string;
}

export interface StudyBlockInput {
  date: string;
  subject: string;
  topic?: string | null;
  title: string;
  duration_minutes: number;
  block_type?: "study" | "mcq_test";
  test_mode?: "subject" | "topic" | null;
  question_count?: number | null;
}

export interface StudyBlockUpdate extends Partial<StudyBlockInput> {
  completed?: boolean;
}

export async function getStudyPlans(): Promise<StudyPlan[]> {
  const response = await authFetch(`${API}/study-plans`);
  await requireOk(response, "Failed to load study plans");
  return response.json();
}

export async function createStudyPlan(input: StudyPlanInput): Promise<StudyPlan> {
  const response = await authFetch(`${API}/study-plans`, {
    method: "POST",
    body: JSON.stringify(input),
  });
  await requireOk(response, "Failed to create study plan");
  return response.json();
}

export async function getStudyPlan(planId: number): Promise<StudyPlan> {
  const response = await authFetch(`${API}/study-plans/${planId}`);
  await requireOk(response, "Failed to load study plan");
  return response.json();
}

export async function updateStudyPlan(
  planId: number,
  input: Partial<StudyPlanInput>,
): Promise<StudyPlan> {
  const response = await authFetch(`${API}/study-plans/${planId}`, {
    method: "PATCH",
    body: JSON.stringify(input),
  });
  await requireOk(response, "Failed to update study plan");
  return response.json();
}

export async function deleteStudyPlan(planId: number): Promise<void> {
  const response = await authFetch(`${API}/study-plans/${planId}`, {
    method: "DELETE",
  });
  await requireOk(response, "Failed to delete study plan");
}

export async function getStudyPlanBlocks(planId: number): Promise<StudyBlock[]> {
  const response = await authFetch(`${API}/study-plans/${planId}/blocks`);
  await requireOk(response, "Failed to load study blocks");
  return response.json();
}

export async function createStudyBlock(
  planId: number,
  input: StudyBlockInput,
): Promise<StudyBlock> {
  const response = await authFetch(`${API}/study-plans/${planId}/blocks`, {
    method: "POST",
    body: JSON.stringify(input),
  });
  await requireOk(response, "Failed to create study block");
  return response.json();
}

export async function updateStudyBlock(
  blockId: number,
  input: StudyBlockUpdate,
): Promise<StudyBlock> {
  const response = await authFetch(`${API}/study-blocks/${blockId}`, {
    method: "PATCH",
    body: JSON.stringify(input),
  });
  await requireOk(response, "Failed to update study block");
  return response.json();
}

export async function deleteStudyBlock(blockId: number): Promise<void> {
  const response = await authFetch(`${API}/study-blocks/${blockId}`, {
    method: "DELETE",
  });
  await requireOk(response, "Failed to delete study block");
}
