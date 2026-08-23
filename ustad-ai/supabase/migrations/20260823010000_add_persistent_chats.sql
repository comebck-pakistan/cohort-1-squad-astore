-- Persistent, user-owned AI Tutor conversations.
-- This migration intentionally uses ordinary CREATE statements so an unexpected
-- pre-existing Phase 2 table causes a clear failure instead of being overwritten.

CREATE TABLE public.chats (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  title text NOT NULL DEFAULT 'New Chat',
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT chats_title_valid
    CHECK (char_length(trim(title)) BETWEEN 1 AND 120),
  CONSTRAINT chats_id_user_unique UNIQUE (id, user_id)
);

CREATE INDEX chats_user_activity_idx
  ON public.chats (user_id, updated_at DESC, id DESC);

CREATE FUNCTION public.set_chats_updated_at()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = ''
AS $$
BEGIN
  NEW.updated_at = now();
  RETURN NEW;
END;
$$;

CREATE TRIGGER set_chats_updated_at
  BEFORE UPDATE ON public.chats
  FOR EACH ROW
  EXECUTE FUNCTION public.set_chats_updated_at();

CREATE TABLE public.chat_messages (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  chat_id uuid NOT NULL,
  user_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  request_id uuid NOT NULL,
  role text NOT NULL,
  content text NOT NULL,
  metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
  created_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT chat_messages_role_valid CHECK (role IN ('user', 'assistant')),
  CONSTRAINT chat_messages_content_valid
    CHECK (char_length(trim(content)) BETWEEN 1 AND 20000),
  CONSTRAINT chat_messages_metadata_object
    CHECK (jsonb_typeof(metadata) = 'object'),
  CONSTRAINT chat_messages_chat_owner_fk
    FOREIGN KEY (chat_id, user_id)
    REFERENCES public.chats(id, user_id)
    ON DELETE CASCADE,
  CONSTRAINT chat_messages_request_role_unique
    UNIQUE (user_id, request_id, role)
);

CREATE INDEX chat_messages_order_idx
  ON public.chat_messages (chat_id, created_at ASC, id ASC);

ALTER TABLE public.chats ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.chat_messages ENABLE ROW LEVEL SECURITY;

GRANT SELECT ON public.chats TO authenticated;
GRANT SELECT ON public.chat_messages TO authenticated;
GRANT ALL ON public.chats, public.chat_messages TO service_role;

CREATE POLICY "users read own chats"
  ON public.chats FOR SELECT TO authenticated
  USING (auth.uid() = user_id);

CREATE POLICY "users read own chat messages"
  ON public.chat_messages FOR SELECT TO authenticated
  USING (
    auth.uid() = user_id
    AND EXISTS (
      SELECT 1
      FROM public.chats
      WHERE chats.id = chat_messages.chat_id
        AND chats.user_id = auth.uid()
    )
  );
