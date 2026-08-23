import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { getSavedQuestionIds, removeSavedQuestion, saveQuestion } from "@/lib/api";

export const savedQuestionKeys = {
  all: ["saved-questions"] as const,
  ids: (questionIds: number[]) =>
    ["saved-question-ids", [...new Set(questionIds)].sort((a, b) => a - b)] as const,
};

export function useSavedQuestionIds(questionIds: number[]) {
  const normalizedIds = [...new Set(questionIds)].sort((a, b) => a - b);

  return useQuery({
    queryKey: savedQuestionKeys.ids(normalizedIds),
    queryFn: () => getSavedQuestionIds(normalizedIds),
    enabled: normalizedIds.length > 0,
    staleTime: 30_000,
  });
}

interface BookmarkMutationContext {
  previousIdQueries: Array<[readonly unknown[], number[] | undefined]>;
}

export function useBookmarkMutation() {
  const queryClient = useQueryClient();

  return useMutation<
    unknown,
    Error,
    { questionId: number; shouldSave: boolean },
    BookmarkMutationContext
  >({
    mutationFn: ({ questionId, shouldSave }) =>
      shouldSave ? saveQuestion(questionId) : removeSavedQuestion(questionId),
    onMutate: async ({ questionId, shouldSave }) => {
      await queryClient.cancelQueries({ queryKey: ["saved-question-ids"] });
      const previousIdQueries = queryClient.getQueriesData<number[]>({
        queryKey: ["saved-question-ids"],
      });

      queryClient.setQueriesData<number[]>({ queryKey: ["saved-question-ids"] }, (current = []) =>
        shouldSave
          ? [...new Set([...current, questionId])]
          : current.filter((id) => id !== questionId),
      );

      return { previousIdQueries };
    },
    onError: (_error, _variables, context) => {
      context?.previousIdQueries.forEach(([key, data]) => {
        queryClient.setQueryData(key, data);
      });
    },
    onSettled: () => {
      void queryClient.invalidateQueries({ queryKey: ["saved-question-ids"] });
      void queryClient.invalidateQueries({ queryKey: savedQuestionKeys.all });
    },
  });
}
