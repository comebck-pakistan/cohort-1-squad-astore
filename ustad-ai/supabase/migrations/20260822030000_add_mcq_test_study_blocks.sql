ALTER TABLE public.study_blocks
  ADD COLUMN block_type text NOT NULL DEFAULT 'study',
  ADD COLUMN test_mode text,
  ADD COLUMN question_count integer;

ALTER TABLE public.study_blocks
  ADD CONSTRAINT study_blocks_block_type_check
    CHECK (block_type IN ('study', 'mcq_test')),
  ADD CONSTRAINT study_blocks_test_mode_check
    CHECK (test_mode IS NULL OR test_mode IN ('subject', 'topic')),
  ADD CONSTRAINT study_blocks_question_count_positive_check
    CHECK (question_count IS NULL OR question_count > 0),
  ADD CONSTRAINT study_blocks_test_config_consistency_check
    CHECK (
      (
        block_type = 'study'
        AND test_mode IS NULL
        AND question_count IS NULL
      )
      OR
      (
        block_type = 'mcq_test'
        AND test_mode IS NOT NULL
        AND question_count IS NOT NULL
        AND question_count > 0
        AND (
          test_mode <> 'topic'
          OR (topic IS NOT NULL AND btrim(topic) <> '')
        )
      )
    );
