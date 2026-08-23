interface Props {
  totalQuestions: number;
  currentQuestion: number;
  answers: number[];
  onSelectQuestion: (index: number) => void;
}

export default function QuestionNavigator({
  totalQuestions,
  currentQuestion,
  answers,
  onSelectQuestion,
}: Props) {
  return (
    <aside className="sticky top-24 h-fit rounded-3xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">

      <h3 className="text-lg font-bold text-slate-900 dark:text-white">
        Question Navigator
      </h3>

      <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
        Jump to any question.
      </p>

      <div className="mt-6 grid grid-cols-5 gap-3">

        {Array.from({
          length: totalQuestions,
        }).map((_, index) => {

          const active = index === currentQuestion;
          const answered = answers[index] !== -1;

          return (

            <button
              key={index}
              onClick={() => onSelectQuestion(index)}
              className={`flex h-11 w-11 items-center justify-center rounded-xl text-sm font-semibold transition-all

              ${
                active
                  ? "bg-blue-600 text-white shadow-lg"
                  : answered
                  ? "bg-green-100 text-green-700 dark:bg-green-900/40 dark:text-green-300"
                  : "bg-slate-100 text-slate-500 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-400"
              }
              `}
            >
              {index + 1}
            </button>

          );
        })}

      </div>

      <div className="mt-8 space-y-3 text-sm">

        <div className="flex items-center gap-3">

          <div className="h-4 w-4 rounded bg-blue-600" />

          <span>Current</span>

        </div>

        <div className="flex items-center gap-3">

          <div className="h-4 w-4 rounded bg-green-400" />

          <span>Answered</span>

        </div>

        <div className="flex items-center gap-3">

          <div className="h-4 w-4 rounded bg-slate-300 dark:bg-slate-700" />

          <span>Not Answered</span>

        </div>

      </div>

    </aside>
  );
}